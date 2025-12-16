"""
OpenAI Scoring Service
AI-powered response evaluation using GPT-4
"""

import json
from typing import Optional

from openai import AsyncOpenAI

from ..lib.settings import get_settings

settings = get_settings()

# Initialize async OpenAI client
client = AsyncOpenAI(api_key=settings.openai_api_key)

# Scoring dimensions with descriptions
SCORING_DIMENSIONS = {
    "communication": "Clarity, articulation, and professional language. How well did they express their thoughts?",
    "relevance": "How directly did the answer address the question? Did they stay on topic?",
    "depth": "Level of detail and thoroughness. Did they provide enough substance?",
    "examples": "Quality and specificity of examples. Did they use concrete, real situations?",
    "structure": "Organization of the response. Did they use frameworks like STAR? Was it logical?",
}

# System prompt for GPT-4 scoring
SCORING_SYSTEM_PROMPT = """You are an expert interview coach and evaluator. Your job is to score interview responses on 5 dimensions.

SCORING DIMENSIONS (each scored 1-10):
1. Communication (1-10): Clarity, articulation, and professional language
2. Relevance (1-10): How directly the answer addresses the question
3. Depth (1-10): Level of detail and thoroughness
4. Examples (1-10): Quality and specificity of concrete examples
5. Structure (1-10): Organization, use of frameworks like STAR

SCORING GUIDELINES:
- 1-3: Poor - Major issues, unfocused, or missing key elements
- 4-5: Below Average - Some issues, needs significant improvement
- 6-7: Average - Acceptable but room for improvement
- 8-9: Good - Strong response with minor improvements possible
- 10: Excellent - Outstanding, exemplary response

For each dimension, provide:
- score: Integer 1-10
- feedback: 1-2 sentence explanation
- highlights: Array of 1-3 specific things done well (if any)
- improvements: Array of 1-3 specific suggestions (if any)

IMPORTANT: Be constructive but honest. The goal is to help the candidate improve.

Respond ONLY with valid JSON in this exact format:
{
  "dimensions": [
    {
      "dimension": "communication",
      "score": 7,
      "feedback": "Clear explanation but could be more concise.",
      "highlights": ["Good professional tone", "Clear vocabulary"],
      "improvements": ["Reduce filler words", "Be more concise"]
    },
    ...
  ],
  "overall_feedback": "One paragraph summary of the response quality and key areas to focus on."
}"""


class OpenAIService:
    """Service for OpenAI GPT-4 operations"""

    @staticmethod
    async def score_response(
        question_text: str,
        response_text: str,
        question_type: Optional[str] = None,
        rubric_good_signals: Optional[list[str]] = None,
        rubric_red_flags: Optional[list[str]] = None,
        role_name: Optional[str] = None,
        level_name: Optional[str] = None,
    ) -> dict:
        """
        Score an interview response using GPT-4.

        Args:
            question_text: The interview question
            response_text: The candidate's response
            question_type: Type of question (behavioral, technical, situational, general)
            rubric_good_signals: Expected positive indicators
            rubric_red_flags: Warning signs to look for
            role_name: Job role being interviewed for
            level_name: Career level (junior, senior, etc.)

        Returns:
            Dict with dimension scores and overall feedback
        """
        # Build context for the prompt
        context_parts = []

        if role_name:
            context_parts.append(f"Role: {role_name}")
        if level_name:
            context_parts.append(f"Level: {level_name}")
        if question_type:
            context_parts.append(f"Question Type: {question_type}")

        context = "\n".join(context_parts) if context_parts else "General interview"

        # Build rubric context if available
        rubric_context = ""
        if rubric_good_signals:
            rubric_context += f"\n\nGood signals to look for:\n- " + "\n- ".join(rubric_good_signals)
        if rubric_red_flags:
            rubric_context += f"\n\nRed flags to watch for:\n- " + "\n- ".join(rubric_red_flags)

        # Build the user prompt
        user_prompt = f"""CONTEXT:
{context}
{rubric_context}

INTERVIEW QUESTION:
{question_text}

CANDIDATE'S RESPONSE:
{response_text}

Please evaluate this response across all 5 dimensions and provide your assessment in JSON format."""

        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SCORING_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,  # Lower temperature for more consistent scoring
                max_tokens=1500,
                response_format={"type": "json_object"},
            )

            # Parse the response
            result_text = response.choices[0].message.content
            result = json.loads(result_text)

            # Validate and normalize the response
            dimensions = result.get("dimensions", [])
            validated_dimensions = []

            for dim in dimensions:
                validated_dimensions.append({
                    "dimension": dim.get("dimension", "unknown"),
                    "score": max(1, min(10, int(dim.get("score", 5)))),  # Clamp to 1-10
                    "feedback": dim.get("feedback", ""),
                    "highlights": dim.get("highlights", []),
                    "improvements": dim.get("improvements", []),
                })

            # Ensure all 5 dimensions are present
            dimension_names = {d["dimension"] for d in validated_dimensions}
            for expected_dim in SCORING_DIMENSIONS.keys():
                if expected_dim not in dimension_names:
                    validated_dimensions.append({
                        "dimension": expected_dim,
                        "score": 5,
                        "feedback": "Unable to evaluate this dimension.",
                        "highlights": [],
                        "improvements": [],
                    })

            return {
                "dimensions": validated_dimensions,
                "overall_feedback": result.get("overall_feedback", ""),
                "model_used": "gpt-4o",
            }

        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse GPT-4 response: {e}")
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")

    @staticmethod
    async def generate_followup_question(
        question_text: str,
        response_text: str,
        dimension_scores: list[dict],
    ) -> str:
        """
        Generate a follow-up question based on the response and scores.

        Targets the weakest dimension to help the candidate elaborate.
        """
        # Find the lowest-scoring dimension
        lowest_dim = min(dimension_scores, key=lambda x: x.get("score", 10))
        weak_area = lowest_dim.get("dimension", "depth")

        prompt = f"""Based on this interview exchange, generate ONE follow-up question that helps the candidate improve their response in the area of {weak_area}.

ORIGINAL QUESTION:
{question_text}

CANDIDATE'S RESPONSE:
{response_text}

WEAK AREA: {weak_area}
FEEDBACK: {lowest_dim.get('feedback', '')}

Generate a natural, conversational follow-up question that:
1. Acknowledges something positive from their response
2. Probes deeper into the weak area
3. Gives them a chance to provide a better example or more detail

Respond with ONLY the follow-up question, nothing else."""

        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=150,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            # Fallback to a generic follow-up
            return f"Can you tell me more about that? Specifically, could you provide a more concrete example?"

    @staticmethod
    async def check_api_health() -> dict:
        """Check if OpenAI API is accessible"""
        try:
            # Simple test call
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": "Say 'OK' if you can hear me."}],
                max_tokens=10,
            )
            return {
                "status": "healthy",
                "model": "gpt-4o",
                "response": response.choices[0].message.content,
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
            }
