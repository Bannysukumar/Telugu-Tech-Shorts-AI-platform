from __future__ import annotations

GROWTH_CATEGORIES = [
    "Artificial intelligence",
    "Programming",
    "Git/GitHub",
    "Web development",
    "Cybersecurity",
    "Blockchain",
    "Cloud computing",
    "DevOps",
    "Databases",
    "Networking",
    "Computer science",
    "Software engineering",
]

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Artificial intelligence": ["ai", "chatgpt", "llm", "machine learning", "openai", "gemini", "neural", "prompt"],
    "Programming": ["python", "java", "javascript", "typescript", "programming", "coding", "function", "oop"],
    "Git/GitHub": ["git", "github", "commit", "pull request", "branch", "merge", "rebase"],
    "Web development": ["html", "css", "react", "next", "api", "frontend", "backend", "http", "browser"],
    "Cybersecurity": ["security", "password", "encryption", "oauth", "firewall", "malware", "xss", "csrf"],
    "Blockchain": ["blockchain", "web3", "crypto", "smart contract", "ethereum", "nft", "defi"],
    "Cloud computing": ["aws", "azure", "gcp", "cloud", "s3", "lambda", "kubernetes"],
    "DevOps": ["docker", "ci/cd", "devops", "pipeline", "container", "terraform", "ansible"],
    "Databases": ["sql", "mongodb", "postgres", "database", "index", "query", "nosql", "redis"],
    "Networking": ["dns", "tcp", "ip", "http", "network", "proxy", "cdn", "latency"],
    "Computer science": ["algorithm", "data structure", "os", "compiler", "complexity", "recursion"],
    "Software engineering": ["testing", "design pattern", "architecture", "refactor", "interview", "career", "agile"],
}

DEFAULT_PUBLISH_SLOTS = ["08:00", "14:00", "20:00"]

RSS_FEEDS = [
    {"name": "Hacker News", "url": "https://hnrss.org/frontpage", "category_hint": "Programming"},
    {"name": "Dev.to", "url": "https://dev.to/feed", "category_hint": "Software engineering"},
    {"name": "GitHub Blog", "url": "https://github.blog/feed/", "category_hint": "Git/GitHub"},
]

GITHUB_SEARCH_QUERIES = [
    "language:Python stars:>5000",
    "language:JavaScript stars:>5000",
    "topic:ai stars:>1000",
    "topic:docker stars:>1000",
    "topic:cybersecurity stars:>500",
]

BEGINNER_TOPIC_TEMPLATES = [
    "What is {subject}?",
    "{subject} explained for beginners",
    "Why {subject} matters for developers",
    "{subject} in 60 seconds",
    "How {subject} works",
]
