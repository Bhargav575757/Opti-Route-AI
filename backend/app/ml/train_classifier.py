import os
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score
import numpy as np

TRAINING_DATA = [
    # ═══════════════════════ SIMPLE prompts ═══════════════════════
    # Factual / Q&A
    ("What is machine learning?", "SIMPLE"),
    ("Define artificial intelligence.", "SIMPLE"),
    ("Who wrote Hamlet?", "SIMPLE"),
    ("What is the capital of France?", "SIMPLE"),
    ("Convert 10 meters to feet.", "SIMPLE"),
    ("Hi, how are you today?", "SIMPLE"),
    ("Translate 'thank you' to Spanish.", "SIMPLE"),
    ("What is 15 multiplied by 12?", "SIMPLE"),
    ("Define Python language.", "SIMPLE"),
    ("What does API stand for?", "SIMPLE"),
    ("Explain the word 'serendipity'.", "SIMPLE"),
    ("List 3 primary colors.", "SIMPLE"),
    ("What year did WWII end?", "SIMPLE"),
    ("How do I spell accommodation?", "SIMPLE"),
    ("Give me a synonym for happy.", "SIMPLE"),
    ("What is the speed of light?", "SIMPLE"),
    ("Name the planets in our solar system.", "SIMPLE"),
    ("What is HTTP?", "SIMPLE"),
    ("Who is the CEO of Tesla?", "SIMPLE"),
    ("What is React?", "SIMPLE"),
    ("What is a database?", "SIMPLE"),
    ("Define cloud computing.", "SIMPLE"),
    ("What does CSS stand for?", "SIMPLE"),
    ("What is an operating system?", "SIMPLE"),
    ("What is the boiling point of water?", "SIMPLE"),
    ("How many continents are there?", "SIMPLE"),
    ("What is TypeScript?", "SIMPLE"),
    ("Who invented the telephone?", "SIMPLE"),
    ("What is DNS?", "SIMPLE"),
    ("Translate 'hello' to French.", "SIMPLE"),
    ("What is the square root of 144?", "SIMPLE"),
    ("Name three programming languages.", "SIMPLE"),
    ("What is an API endpoint?", "SIMPLE"),
    ("What is the currency of Japan?", "SIMPLE"),
    ("What does HTML stand for?", "SIMPLE"),
    ("How many hours in a day?", "SIMPLE"),
    ("What is Kubernetes?", "SIMPLE"),
    ("Define blockchain in one sentence.", "SIMPLE"),
    ("What is the population of India?", "SIMPLE"),
    ("Name three cloud service providers.", "SIMPLE"),
    # Short answers / simple tasks / basic programming exercises
    ("Summarize this in one line: AI is the future.", "SIMPLE"),
    ("What is the difference between RAM and ROM?", "SIMPLE"),
    ("Give me a fun fact about cats.", "SIMPLE"),
    ("What color is the sky?", "SIMPLE"),
    ("What is 2 + 2?", "SIMPLE"),
    ("Write a Python program to add two numbers.", "SIMPLE"),
    ("Print Hello World in Python.", "SIMPLE"),
    ("Write a Python function to check whether a number is even or odd.", "SIMPLE"),
    ("Explain what a Python variable is.", "SIMPLE"),
    ("Write a Python program to swap two numbers.", "SIMPLE"),
    ("Write a function in Python to calculate the square of a number.", "SIMPLE"),
    ("Print numbers from 1 to 10 in Python.", "SIMPLE"),
    ("How do I declare a list in Python?", "SIMPLE"),
    ("Write a Python snippet to find the length of a string.", "SIMPLE"),
    ("Check if a number is positive or negative in Python.", "SIMPLE"),

    # ═══════════════════════ MODERATE prompts ═══════════════════════
    # Coding tasks
    ("Write a Python function to check if a string is a palindrome.", "MODERATE"),
    ("Summarize the main themes of 1984 in three paragraphs.", "MODERATE"),
    ("Compare and contrast REST APIs and GraphQL.", "MODERATE"),
    ("Explain how HTTP requests work step by step.", "MODERATE"),
    ("Draft a professional email asking for a meeting reschedule.", "MODERATE"),
    ("Write a SQL query to select all active users grouped by country.", "MODERATE"),
    ("Explain the difference between process and thread in operating systems.", "MODERATE"),
    ("How do I fix CORS issue in FastAPI backend?", "MODERATE"),
    ("Summarize this text into key bullet points.", "MODERATE"),
    ("Write a React hook for fetching data from an API.", "MODERATE"),
    ("Explain how gradient descent works in simple terms.", "MODERATE"),
    ("Create a 7-day workout plan for beginners.", "MODERATE"),
    ("Translate this news article into French with formal tone.", "MODERATE"),
    ("How do Docker containers differ from virtual machines?", "MODERATE"),
    ("Write a Python function that sorts a list using merge sort algorithm.", "MODERATE"),
    ("Write a Python program to find the second-largest element in an array without sorting.", "MODERATE"),
    ("Implement binary search and explain its time complexity.", "MODERATE"),
    ("Compare Logistic Regression and Random Forest with examples.", "MODERATE"),
    ("Implement a binary search function in JavaScript.", "MODERATE"),
    ("Create a Flask REST API with CRUD operations for a to-do list.", "MODERATE"),
    ("Write Python code to read a CSV file and calculate the average of a column.", "MODERATE"),
    ("Explain the SOLID principles with code examples.", "MODERATE"),
    ("Write a bash script that monitors disk usage and sends an alert.", "MODERATE"),
    ("Implement a stack data structure in Python with push, pop, and peek.", "MODERATE"),
    ("Create a React component that displays a filterable table of products.", "MODERATE"),
    ("Write a SQL query with joins to find customers who placed orders in the last 30 days.", "MODERATE"),
    ("Build a simple authentication middleware for Express.js.", "MODERATE"),
    ("Write unit tests for a calculator class in Python using pytest.", "MODERATE"),
    ("Explain the observer design pattern with a real-world example.", "MODERATE"),
    ("Write a Python decorator that caches function results.", "MODERATE"),
    ("Implement a rate limiter using the token bucket algorithm.", "MODERATE"),
    ("Describe the differences between SQL and NoSQL databases with examples.", "MODERATE"),
    ("Create a responsive navigation bar using HTML, CSS, and JavaScript.", "MODERATE"),
    ("Write a Python script to scrape headlines from a news website.", "MODERATE"),
    ("Explain how JWT authentication works in web applications.", "MODERATE"),
    ("Write a function to validate an email address using regex in Python.", "MODERATE"),
    ("Create a Docker Compose file for a Node.js app with MongoDB.", "MODERATE"),
    ("Write a blog post about the benefits of microservices architecture.", "MODERATE"),
    ("Implement a linked list in Java with insert and delete operations.", "MODERATE"),
    ("Explain the CAP theorem and its implications for distributed databases.", "MODERATE"),
    ("Write a machine learning pipeline in scikit-learn for text classification.", "MODERATE"),
    ("Create a GitHub Actions workflow for CI/CD of a Python project.", "MODERATE"),

    # ═══════════════════════ COMPLEX prompts ═══════════════════════
    ("Design a microservices architecture for a high-frequency trading platform handling 1M TPS.", "COMPLEX"),
    ("Refactor this 500-line legacy C++ memory management code to be thread-safe with zero data races.", "COMPLEX"),
    ("Derive the mathematical proof for backpropagation in deep neural networks with arbitrary activation functions.", "COMPLEX"),
    ("Analyze the geopolitical and economic implications of global semiconductor supply chain shifts.", "COMPLEX"),
    ("Write a complete custom compiler frontend in Rust for a toy imperative language.", "COMPLEX"),
    ("Architect a cost-aware multi-LLM routing engine with fallback mechanisms and real-time latency monitoring.", "COMPLEX"),
    ("Debug this complex distributed deadlock scenario across Redis, PostgreSQL, and Kafka cluster.", "COMPLEX"),
    ("Formulate a comprehensive cybersecurity strategy for zero-trust enterprise infrastructure.", "COMPLEX"),
    ("Provide a detailed step-by-step mathematical optimization proof for SVM dual formulation using KKT conditions.", "COMPLEX"),
    ("Write an enterprise-grade Kubernetes operator in Go to manage distributed database sharding.", "COMPLEX"),
    ("Design a real-time recommendation engine using collaborative filtering and deep learning, handling 10M users with sub-100ms latency.", "COMPLEX"),
    ("Architect a multi-tenant SaaS platform with row-level security, tenant isolation, custom domains, and auto-scaling on AWS.", "COMPLEX"),
    ("Write a complete implementation of the Raft consensus algorithm in Rust with leader election and log replication.", "COMPLEX"),
    ("Design and implement a custom neural network framework from scratch in Python with automatic differentiation.", "COMPLEX"),
    ("Create a comprehensive disaster recovery plan for a globally distributed PostgreSQL cluster with RPO < 1 minute.", "COMPLEX"),
    ("Analyze and optimize a complex SQL query plan involving 8 table joins, window functions, and CTEs on a 500M row dataset.", "COMPLEX"),
    ("Design an event-driven architecture using CQRS and event sourcing patterns for an e-commerce platform handling 50K orders per second.", "COMPLEX"),
    ("Write a complete WebAssembly compiler backend that targets RISC-V assembly from a typed intermediate representation.", "COMPLEX"),
    ("Architect a federated machine learning system with differential privacy guarantees for healthcare data across multiple hospitals.", "COMPLEX"),
    ("Design a real-time fraud detection pipeline using Apache Kafka, Flink, and feature stores with model serving at scale.", "COMPLEX"),
    ("Create a comprehensive performance benchmarking framework that evaluates LLM response quality across reasoning, coding, and creative tasks.", "COMPLEX"),
    ("Design a database migration strategy for converting a monolithic 2TB Oracle database to microservice-owned PostgreSQL instances with zero downtime.", "COMPLEX"),
    ("Implement a lock-free concurrent hash map in C++ with memory reclamation using hazard pointers.", "COMPLEX"),
    ("Architect a multi-region active-active database deployment with conflict resolution, ensuring strong consistency guarantees.", "COMPLEX"),
    ("Write a detailed technical specification for a code review AI agent with static analysis, security scanning, and performance profiling.", "COMPLEX"),
    ("Design a scalable distributed microservices architecture with fault tolerance and load balancing.", "COMPLEX"),
    ("Build an enterprise RAG system with hybrid search, reranking, evaluation and hallucination reduction.", "COMPLEX"),
    ("Design an intelligent multi-provider LLM routing system with caching, fallback, cost optimization and quality evaluation.", "COMPLEX"),
    ("Architect a high-availability Kubernetes platform with multi-region failover, observability, and zero-trust security.", "COMPLEX"),
]


def train():
    texts, labels = zip(*TRAINING_DATA)

    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=(1, 3),
            min_df=1,
            max_df=0.95,
            max_features=5000,
            sublinear_tf=True
        )),
        ('clf', GradientBoostingClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.1,
            min_samples_split=3,
            min_samples_leaf=2,
            random_state=42
        ))
    ])

    # Cross-validation to verify quality
    scores = cross_val_score(pipeline, texts, labels, cv=3, scoring='accuracy')
    print(f"Cross-validation accuracy: {np.mean(scores):.2f} (+/- {np.std(scores):.2f})")

    # Train on full dataset
    pipeline.fit(texts, labels)

    os.makedirs("app/ml/model", exist_ok=True)
    model_path = "app/ml/model/complexity_model.pkl"
    joblib.dump(pipeline, model_path)
    print(f"Model trained and saved successfully to {model_path}")

    # Quick sanity check
    test_prompts = [
        ("What is Python?", "SIMPLE"),
        ("Write a Python function for merge sort", "MODERATE"),
        ("Design a microservices architecture for a trading platform", "COMPLEX"),
    ]
    for prompt, expected in test_prompts:
        pred = pipeline.predict([prompt])[0]
        prob = pipeline.predict_proba([prompt])[0].max()
        status = "✓" if pred == expected else "✗"
        print(f"  {status} '{prompt[:50]}...' → {pred} ({prob:.0%}) [expected: {expected}]")


if __name__ == "__main__":
    train()
