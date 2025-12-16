"""
Data Science Interview Dataset Loader
ML, Statistics, and Data Science interview questions
"""

from dataclasses import dataclass, field
from typing import Optional
import asyncio


@dataclass
class DataScienceQuestion:
    """Data science interview question"""
    question_text: str
    answer_text: Optional[str] = None
    category: str = 'technical'  # statistics, ml, coding, case_study, behavioral
    subcategory: Optional[str] = None
    difficulty: int = 3
    company: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    source: str = ''


class DataScienceInterviewLoader:
    """
    Loads data science interview questions:
    - Statistics and probability
    - Machine learning concepts
    - SQL and data manipulation
    - Case studies
    - FAANG-style questions
    """

    DATA_SCIENCE_QUESTIONS = {
        'statistics': [
            {
                'question': 'Explain the difference between Type I and Type II errors.',
                'answer': 'Type I error (false positive): Rejecting a true null hypothesis. Type II error (false negative): Failing to reject a false null hypothesis. There\'s a tradeoff - reducing one often increases the other. Example: Type I = convicting an innocent person; Type II = letting a guilty person go free.',
                'difficulty': 2,
                'tags': ['hypothesis-testing', 'statistics', 'fundamentals']
            },
            {
                'question': 'What is p-value and how do you interpret it?',
                'answer': 'P-value is the probability of observing results at least as extreme as the actual results, assuming the null hypothesis is true. A small p-value (typically < 0.05) suggests the observed data is unlikely under the null hypothesis. It does NOT tell you the probability that the null hypothesis is true.',
                'difficulty': 2,
                'tags': ['hypothesis-testing', 'p-value', 'statistics']
            },
            {
                'question': 'Explain the Central Limit Theorem and why it\'s important.',
                'answer': 'CLT states that the sampling distribution of the sample mean approaches a normal distribution as sample size increases, regardless of the population distribution. Important because: 1) Allows use of normal distribution for inference, 2) Forms basis for confidence intervals and hypothesis tests, 3) Works with sufficiently large samples (n > 30 typically).',
                'difficulty': 3,
                'tags': ['statistics', 'clt', 'sampling']
            },
            {
                'question': 'What is the difference between correlation and causation?',
                'answer': 'Correlation measures the strength of association between variables. Causation means one variable directly affects another. Correlation does not imply causation - there may be confounding variables, reverse causation, or coincidence. Establishing causation requires controlled experiments or careful causal inference methods.',
                'difficulty': 2,
                'tags': ['statistics', 'causation', 'fundamentals']
            },
            {
                'question': 'Explain Bayes\' Theorem and give an example application.',
                'answer': 'Bayes\' Theorem: P(A|B) = P(B|A) * P(A) / P(B). It updates prior probability with new evidence. Example: Medical testing - if a test is 99% accurate and disease affects 1% of population, a positive result doesn\'t mean 99% chance of disease. You need to account for base rate.',
                'difficulty': 3,
                'tags': ['bayesian', 'probability', 'statistics']
            },
            {
                'question': 'What is the difference between standard deviation and standard error?',
                'answer': 'Standard deviation measures spread of individual data points around the mean. Standard error (SE = SD/√n) measures spread of sample means around the population mean. SD describes variability in data; SE describes precision of the sample mean estimate. SE decreases with larger samples.',
                'difficulty': 2,
                'tags': ['statistics', 'variance', 'sampling']
            },
        ],

        'machine_learning': [
            {
                'question': 'Explain the bias-variance tradeoff.',
                'answer': 'Bias: Error from simplifying assumptions in the model (underfitting). Variance: Error from sensitivity to small fluctuations in training data (overfitting). Total error = Bias² + Variance + Irreducible error. Simple models: high bias, low variance. Complex models: low bias, high variance. Goal is to find the sweet spot.',
                'difficulty': 3,
                'tags': ['ml-fundamentals', 'bias-variance', 'model-selection'],
                'company': 'Google'
            },
            {
                'question': 'What is regularization and why is it useful?',
                'answer': 'Regularization adds a penalty term to the loss function to prevent overfitting. L1 (Lasso): Adds absolute value of coefficients, produces sparse models (feature selection). L2 (Ridge): Adds squared coefficients, shrinks all coefficients. Elastic Net: Combines L1 and L2. Helps when features >> samples or multicollinearity exists.',
                'difficulty': 3,
                'tags': ['regularization', 'overfitting', 'model-selection'],
                'company': 'Facebook'
            },
            {
                'question': 'Explain cross-validation and its purpose.',
                'answer': 'Cross-validation evaluates model performance by training on subsets of data and testing on held-out portions. K-fold CV: Split data into k parts, train on k-1, test on 1, rotate. Purpose: More reliable performance estimate than single train/test split, helps detect overfitting, uses all data for both training and testing.',
                'difficulty': 2,
                'tags': ['cross-validation', 'model-evaluation', 'fundamentals']
            },
            {
                'question': 'What\'s the difference between bagging and boosting?',
                'answer': 'Bagging (Bootstrap Aggregating): Train multiple models on random subsets with replacement, combine predictions by averaging/voting. Reduces variance. Example: Random Forest. Boosting: Train models sequentially, each focusing on errors of previous models. Reduces bias. Example: XGBoost, AdaBoost. Boosting can overfit if not regularized.',
                'difficulty': 3,
                'tags': ['ensemble-methods', 'bagging', 'boosting'],
                'company': 'Amazon'
            },
            {
                'question': 'How do you handle imbalanced classes in classification?',
                'answer': 'Options: 1) Resampling - oversample minority (SMOTE) or undersample majority, 2) Class weights - penalize misclassifying minority more, 3) Different metrics - use F1, precision-recall instead of accuracy, 4) Anomaly detection approach, 5) Cost-sensitive learning. Choice depends on context and business cost of different errors.',
                'difficulty': 3,
                'tags': ['classification', 'imbalanced-data', 'resampling'],
                'company': 'Netflix'
            },
            {
                'question': 'Explain how a Random Forest works.',
                'answer': 'Random Forest is an ensemble of decision trees. Each tree is trained on a bootstrap sample (bagging) with random feature subsets at each split. Predictions are averaged (regression) or voted (classification). Benefits: Reduces overfitting vs. single tree, handles non-linear relationships, provides feature importance. Hyperparameters: number of trees, max depth, min samples per leaf.',
                'difficulty': 3,
                'tags': ['random-forest', 'ensemble-methods', 'decision-trees']
            },
            {
                'question': 'What is gradient descent and how does it work?',
                'answer': 'Gradient descent is an optimization algorithm that iteratively adjusts parameters to minimize a loss function. It computes the gradient (partial derivatives) and moves in the opposite direction. Learning rate controls step size. Variants: Batch (full dataset), Stochastic (one sample), Mini-batch (subset). SGD is faster but noisier.',
                'difficulty': 3,
                'tags': ['optimization', 'gradient-descent', 'neural-networks']
            },
            {
                'question': 'How would you evaluate a recommendation system?',
                'answer': 'Offline metrics: Precision@k, Recall@k, NDCG (ranking quality), MAE/RMSE (rating prediction). Online metrics: Click-through rate, conversion rate, engagement time. Also consider: Coverage (% of items recommended), Diversity (variety in recommendations), Novelty (recommending non-obvious items). A/B testing is essential for final evaluation.',
                'difficulty': 4,
                'tags': ['recommendation-systems', 'evaluation', 'metrics'],
                'company': 'Netflix'
            },
        ],

        'deep_learning': [
            {
                'question': 'Explain how backpropagation works.',
                'answer': 'Backpropagation computes gradients for each weight by applying the chain rule backward through the network. Forward pass: compute outputs and loss. Backward pass: compute gradient of loss with respect to each weight, layer by layer from output to input. Gradients are used to update weights via gradient descent.',
                'difficulty': 4,
                'tags': ['neural-networks', 'backpropagation', 'deep-learning']
            },
            {
                'question': 'What is the vanishing gradient problem and how do you address it?',
                'answer': 'Gradients become very small as they propagate back through many layers, making early layers learn slowly. Solutions: 1) ReLU activation instead of sigmoid/tanh, 2) Batch normalization, 3) Residual connections (skip connections), 4) Better initialization (Xavier, He), 5) LSTM/GRU for RNNs.',
                'difficulty': 4,
                'tags': ['neural-networks', 'vanishing-gradient', 'deep-learning']
            },
            {
                'question': 'What is dropout and why does it help?',
                'answer': 'Dropout randomly sets a fraction of neurons to zero during training. This prevents co-adaptation of neurons, acts as regularization, and can be seen as training an ensemble of networks. At inference, all neurons are used but scaled by dropout probability. Typical dropout rates: 0.2-0.5.',
                'difficulty': 3,
                'tags': ['regularization', 'dropout', 'neural-networks']
            },
            {
                'question': 'Explain the architecture of a transformer model.',
                'answer': 'Transformers use self-attention to process sequences in parallel. Components: 1) Token embeddings + positional encoding, 2) Multi-head self-attention (queries, keys, values), 3) Feed-forward layers, 4) Layer normalization, 5) Residual connections. Encoder processes input, decoder generates output. Basis for BERT, GPT, etc.',
                'difficulty': 5,
                'tags': ['transformers', 'attention', 'nlp'],
                'company': 'Google'
            },
        ],

        'sql_coding': [
            {
                'question': 'Write a SQL query to find the second highest salary from an Employee table.',
                'answer': 'SELECT MAX(salary) FROM Employee WHERE salary < (SELECT MAX(salary) FROM Employee); OR: SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1; OR with window function: SELECT salary FROM (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) as rnk FROM Employee) t WHERE rnk = 2;',
                'difficulty': 2,
                'tags': ['sql', 'subquery', 'window-functions']
            },
            {
                'question': 'How would you find duplicate rows in a table?',
                'answer': 'SELECT column1, column2, COUNT(*) FROM table GROUP BY column1, column2 HAVING COUNT(*) > 1; For all duplicates with row details: SELECT * FROM table t1 WHERE EXISTS (SELECT 1 FROM table t2 WHERE t1.col = t2.col AND t1.id != t2.id);',
                'difficulty': 2,
                'tags': ['sql', 'duplicates', 'group-by']
            },
            {
                'question': 'Explain the difference between INNER JOIN, LEFT JOIN, and FULL OUTER JOIN.',
                'answer': 'INNER JOIN: Returns only matching rows from both tables. LEFT JOIN: Returns all rows from left table, matched rows from right (NULL if no match). RIGHT JOIN: Opposite of LEFT. FULL OUTER JOIN: Returns all rows from both tables, with NULLs where no match. CROSS JOIN: Cartesian product of both tables.',
                'difficulty': 2,
                'tags': ['sql', 'joins', 'fundamentals']
            },
            {
                'question': 'Write a query to calculate running total of sales by date.',
                'answer': 'SELECT date, sales, SUM(sales) OVER (ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as running_total FROM sales_table; Or with self-join: SELECT a.date, a.sales, SUM(b.sales) FROM sales a JOIN sales b ON b.date <= a.date GROUP BY a.date, a.sales;',
                'difficulty': 3,
                'tags': ['sql', 'window-functions', 'running-total'],
                'company': 'Amazon'
            },
        ],

        'case_study': [
            {
                'question': 'How would you design an A/B test for a new feature?',
                'answer': 'Steps: 1) Define hypothesis and success metrics (primary and guardrail), 2) Calculate sample size based on minimum detectable effect and power, 3) Determine randomization unit and stratification, 4) Run for sufficient duration (account for novelty effects, weekly patterns), 5) Check for statistical significance and practical significance, 6) Consider segmentation analysis. Address: network effects, selection bias, multiple testing correction.',
                'difficulty': 4,
                'tags': ['ab-testing', 'experimentation', 'statistics'],
                'company': 'Meta'
            },
            {
                'question': 'User engagement dropped 10% this week. How would you investigate?',
                'answer': 'Framework: 1) Verify the data - is the metric correct, any logging issues? 2) Segment the drop - which user segments, platforms, features affected? 3) Timeline correlation - any recent changes (releases, marketing, external events)? 4) Compare to historical patterns - is this within normal variance? 5) Drill down - which engagement components dropped? 6) Hypothesis testing - A/B test any suspected causes. 7) Communicate findings with confidence levels.',
                'difficulty': 4,
                'tags': ['metric-investigation', 'root-cause-analysis', 'product'],
                'company': 'Facebook'
            },
            {
                'question': 'Design a fraud detection system for an e-commerce platform.',
                'answer': 'Components: 1) Feature engineering - user behavior patterns, transaction velocity, device fingerprinting, network analysis, 2) Model selection - ensemble of rules + ML (RF, XGBoost), consider false positive cost, 3) Real-time scoring pipeline with latency requirements, 4) Feedback loop for model updates, 5) Manual review queue with priority scoring, 6) Metrics: precision/recall tradeoff based on business cost, fraud rate, review capacity.',
                'difficulty': 5,
                'tags': ['fraud-detection', 'ml-system-design', 'classification'],
                'company': 'Stripe'
            },
        ],

        'product': [
            {
                'question': 'How would you measure the success of a search feature?',
                'answer': 'Metrics hierarchy: 1) North star: User task completion rate, 2) Search quality: Click-through rate, abandonment rate, zero-result rate, time to first click, 3) Engagement: Searches per session, return user searches, 4) Long-term: User retention correlation. Consider segmentation by query type, user type. Watch for gaming - users might click bad results.',
                'difficulty': 3,
                'tags': ['product-metrics', 'search', 'measurement'],
                'company': 'Google'
            },
            {
                'question': 'If you could only track three metrics for an app, what would they be?',
                'answer': 'Framework: Acquisition, Engagement, Monetization. 1) DAU/MAU ratio - engagement health, 2) Retention (D1/D7/D30) - stickiness and product-market fit, 3) Revenue per user or conversion rate - business health. These cover user growth, product value, and business sustainability. Specific metrics depend on business model.',
                'difficulty': 3,
                'tags': ['product-metrics', 'kpis', 'measurement']
            },
        ],
    }

    def __init__(self):
        self.questions = []

    async def load_all(self) -> list[DataScienceQuestion]:
        """Load all data science interview questions"""
        all_questions = []

        for category, questions in self.DATA_SCIENCE_QUESTIONS.items():
            for q in questions:
                all_questions.append(DataScienceQuestion(
                    question_text=q['question'],
                    answer_text=q.get('answer'),
                    category='technical',
                    subcategory=category,
                    difficulty=q.get('difficulty', 3),
                    company=q.get('company'),
                    tags=q.get('tags', []),
                    source=f'curated:data_science:{category}'
                ))

        print(f"[DataScienceLoader] Loaded {len(all_questions)} data science questions")
        return all_questions


# Test
if __name__ == "__main__":
    async def test():
        loader = DataScienceInterviewLoader()
        questions = await loader.load_all()
        print(f"\nLoaded {len(questions)} questions")

        by_cat = {}
        for q in questions:
            by_cat[q.subcategory] = by_cat.get(q.subcategory, 0) + 1

        print("\nBy subcategory:")
        for cat, count in sorted(by_cat.items()):
            print(f"  {cat}: {count}")

    asyncio.run(test())
