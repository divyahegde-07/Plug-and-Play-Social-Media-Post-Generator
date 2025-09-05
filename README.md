# Capital X Multi-Agent Social Media Post Generator

A sophisticated AI-powered pipeline that transforms financial articles into compliant, engaging social media content optimized for LinkedIn and Twitter. Built with a 5-agent architecture using OpenAI's GPT models, this system automates the entire content creation process from web scraping to platform-optimized post generation.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Key Features](#key-features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Input/Output Format](#inputoutput-format)
- [Agent Details](#agent-details)
- [Requirements](#requirements)
- [Contributing](#contributing)

## Overview

This system processes Capital X financial articles and generates multiple social media post variations through a sequential 5-agent pipeline. Each agent specializes in a specific aspect of content processing, from initial analysis to final post generation, ensuring high-quality, compliant, and engaging social media content.

The system leverages few-shot learning from successful human-written examples and incorporates financial compliance requirements to produce posts that maintain Capital X's professional brand voice while maximizing engagement.

## Architecture

### Multi-Agent Pipeline Design

The system employs a sequential processing pipeline where each agent performs a specialized task:

```
Article URL → Agent1 → Agent2 → Agent3 → Agent4 → Agent5 → Generated Posts
```

**Agent Workflow:**

1. **Agent1 (Article Analyzer)**: Web scraping and metadata extraction
2. **Agent2 (Content Extractor)**: Social element identification and content analysis  
3. **Agent3 (Platform Adapter)**: Platform-specific requirement configuration
4. **Agent4 (Compliance Checker)**: Financial regulation compliance verification
5. **Agent5 (Post Generator)**: Final post creation using few-shot learning

### Data Flow

Each agent enriches the `ArticleData` object with additional information:

```python
ArticleData:
  - post_id, url, title, content
  - target_audience, content_type, financial_topics
  - key_points, platform_requirements
  - compliance_notes, generated_posts
  - processing_metadata (timing, success metrics)
```

## Key Features

- **Multi-Agent Architecture**: Specialized agents for scraping, analysis, platform adaptation, compliance, and generation
- **Web Scraping**: Selenium-based extraction handling JavaScript-heavy Capital X websites
- **Few-Shot Learning**: Learns from successful human examples grouped by article URL
- **Platform Optimization**: Different strategies and formatting for LinkedIn vs Twitter
- **Financial Compliance**: Built-in FINRA/SEC regulation checking and safe language validation
- **Configurable**: All model settings, temperatures, and platforms controlled via YAML configuration
- **Scalable**: Batch processing with comprehensive metadata tracking and error handling
- **Professional Output**: Maintains Capital X's brand voice and investment expertise positioning

## Installation

### Prerequisites

- Python 3.8 or higher
- Chrome browser (for Selenium web scraping)
- OpenAI API key

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd multi_agent_post_generator
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   # Create .env file in project root
   echo "OPENAI_API_KEY=your_openai_api_key_here" > .env
   ```

4. **Configure settings (optional)**
   ```bash
   # Edit config/config.yaml to customize:
   # - Model temperatures and types
   # - Target platforms
   # - Agent-specific settings
   # - Disclosure URLs
   ```

## Configuration

The system is configured via `config/config.yaml`:

```yaml
# Model Configuration
models:
  analysis_model: "gpt-3.5-turbo"    # For analysis tasks
  generation_model: "gpt-4"         # For post generation

# Platform Settings  
platforms:
  - "linkedin"
  - "twitter"

# Agent Configuration
agents:
  agent1_scraping:
    temperature: 0.1              # Low for consistent analysis
  agent2_extraction:
    temperature: 0.2              # Slight creativity for social elements
  agent4_compliance:
    temperature: 0.1              # Strict for compliance
  agent5_generation:
    temperature: 0.8              # High creativity for engaging posts
    disclosure_url: "https://bit.ly/2JzEDWl"
```

## Usage

### Basic Usage

```python
from src.pipeline import CapitalGroupPipeline

# Initialize pipeline
pipeline = CapitalGroupPipeline()

# Process single article
result = pipeline.process_article(
    post_id="123", 
    url="https://www.capitalx.com/insights/article"
)

# Access generated posts
posts = result["posts"]
for post in posts:
    print(f"{post['platform']}: {post['post_content']}")
```

### Batch Processing

```python
from src.data_loader import DataLoader

# Load test data
test_data = DataLoader.load_test_data("data/test.xlsx")

# Process multiple articles
results = []
for article in test_data:
    result = pipeline.process_article(article["post_id"], article["url"])
    results.append(result)

# Save to CSV
pipeline.save_results_csv(results, "my_results.csv")
```

## Testing

### Quick Test with Sample Data

```bash
python test_pipeline.py
```

This runs the complete pipeline on the first 3 articles from `data/test.xlsx` and displays detailed results from each agent.

### Test Output

The test script shows:
- **Agent 1**: Article analysis (title, audience, topics, experts)
- **Agent 2**: Content extraction (hooks, value propositions, CTAs)
- **Agent 3**: Platform adaptation (character limits, tone, strategies)
- **Agent 4**: Compliance checking (requirements, safe language)
- **Agent 5**: Post generation (variations, character counts, compliance)
- **Metadata**: Processing times, success rates, content statistics

### Custom Testing

```python
# Test specific functionality
from src.pipeline import CapitalGroupPipeline

pipeline = CapitalGroupPipeline()

# Test single article
result = pipeline.process_article(
    "test_001", 
    "https://www.capitalx.com/your-article-url"
)

print(f"Success: {result['success']}")
print(f"Generated {len(result['posts'])} posts")
```

## Project Structure

```
multi_agent_post_generator/
├── config/
│   └── config.yaml              # Configuration settings
├── data/
│   ├── test.xlsx               # Input test articles  
│   ├── train_data_with_content.csv # Training examples
│   └── output/                 # Generated results
│       ├── results.csv         # Post outputs
│       └── evaluation_results.csv
├── src/
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── agent1_article_analyzer.py    # Web scraping & analysis
│   │   ├── agent2_content_extractor.py   # Social element extraction
│   │   ├── agent3_platform_adapter.py    # Platform optimization
│   │   ├── agent4_compliance_checker.py  # Financial compliance
│   │   ├── agent5_post_generator.py      # Post generation
│   │   └── scraper.py                    # Selenium web scraping
│   ├── data_loader.py          # Data handling utilities
│   ├── data_structures.py      # Core data models
│   └── pipeline.py             # Main orchestrator
├── test_pipeline.py            # Testing script
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Input/Output Format

### Input Data Format

Test data in `data/test.xlsx`:
```
postId | URL
123    | https://www.capitalx.com/insights/article-1
124    | https://www.capitalx.com/insights/article-2
```

Training data in `data/train_data_with_content.csv`:
```
postId | postOriginal | URL | article_content
456    | "Expert insights on..." | https://... | "Article content..."
```

### Output Format

Generated posts in CSV format:
```csv
postId,posturl,platform_type,generated_post
123,https://www.capitalx.com/article,linkedin,"Discover expert insights on market trends..."
123,https://www.capitalx.com/article,twitter,"Market insights from Capital X experts..."
```

## Agent Details

### Agent 1: Article Analyzer
- **Purpose**: Web scraping and metadata extraction
- **Model**: GPT-3.5-turbo (temperature: 0.1)
- **Output**: Title, audience, content type, financial topics, featured experts
- **Technology**: Selenium WebDriver with Chrome headless browser

### Agent 2: Content Extractor  
- **Purpose**: Identify social media elements
- **Model**: GPT-3.5-turbo (temperature: 0.2)
- **Output**: Social hooks, value propositions, key statistics, CTAs, questions
- **Focus**: Extracting shareable, engaging content elements

### Agent 3: Platform Adapter
- **Purpose**: Configure platform-specific requirements
- **Technology**: Rule-based configuration
- **Output**: Character limits, hashtag counts, tone specifications, variation strategies
- **Platforms**: LinkedIn (professional, longer form) and Twitter (concise, engaging)

### Agent 4: Compliance Checker
- **Purpose**: Ensure financial regulation compliance
- **Model**: GPT-3.5-turbo (temperature: 0.1)
- **Output**: Compliance requirements, safe language, prohibited phrases
- **Standards**: FINRA, SEC, investment company advertising rules

### Agent 5: Post Generator
- **Purpose**: Generate final social media posts
- **Model**: GPT-4 (temperature: 0.8)
- **Technology**: Few-shot learning from training examples
- **Output**: 2 variations per platform, character counts, compliance verification
- **Strategy**: Hook-based, question-based, insight-based approaches

## Requirements

### System Requirements
- Python 3.8+
- Chrome browser
- 4GB+ RAM recommended
- Internet connection for OpenAI API and web scraping

### Python Dependencies
```
pandas>=2.0.0
openai>=1.0.0
pyyaml>=6.0
python-dotenv>=1.0.0
requests>=2.28.0
beautifulsoup4>=4.11.0
selenium>=4.15.0
webdriver-manager>=4.0.0
```

### API Requirements
- OpenAI API key with GPT-3.5-turbo and GPT-4 access
- Sufficient API quota for processing (estimated 0.10-0.50 USD per article)

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Make your changes following the existing code style
4. Add tests for new functionality
5. Update documentation as needed
6. Commit your changes (`git commit -am 'Add new feature'`)
7. Push to the branch (`git push origin feature/improvement`)
8. Create a Pull Request

### Development Guidelines

- Follow existing agent architecture patterns
- Maintain comprehensive logging throughout the pipeline
- Add configuration options for new features
- Include error handling and fallback mechanisms
- Update tests and documentation for any changes

---

**Note**: This system is designed for Capital X's specific content and compliance requirements. Adaptation for other financial institutions may require modifications to compliance rules, brand voice, and content strategies.