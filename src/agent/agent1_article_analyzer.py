'''
This class is the first agent in the pipeline. It is responsible for analyzing the article and extracting the key metadata. 
It extracts the following metadata: Title, Target audience, Content type, Financial topics, Key insights, Featured experts, Expert titles, Main value.
It also scrapes the article content if it is not provided. This uses analysis_model to get these values.
'''

import time
import logging
import json
import re
from .scraper import scrape_with_selenium
from ..data_structures import ArticleData

logger = logging.getLogger(__name__)


class Agent1_ArticleAnalyzer:
    
    def __init__(self, openai_client, model="gpt-3.5-turbo", config=None):
        self.client = openai_client
        self.model = model
        self.config = config or {}
        self.temperature = self.config.get("temperature", 0.1)  # Default to 0.1
    
    def process(self, data: ArticleData) -> ArticleData:
        logger.info(f"Agent 1: Analyzing article {data.post_id}")
        
        start_time = time.time()
        
        # Scrape article content
        if not data.content:
            data.content = self._scrape_capital_group_article(data.url)
        
        # Analyze article
        analysis = self._analyze_article(data)
        
        # Update data object
        data.title = analysis.get("title", "Capital X Article")
        data.target_audience = analysis.get("target_audience", "individual_investors")
        data.content_type = analysis.get("content_type", "educational")
        data.financial_topics = analysis.get("financial_topics", ["investing"])
        
        # Store expert information
        data.processing_metadata["featured_experts"] = analysis.get("featured_experts", [])
        data.processing_metadata["expert_titles"] = analysis.get("expert_titles", [])
        
        # Track processing metadata
        data.processing_metadata["agent1_time"] = round(time.time() - start_time, 2)
        data.processing_metadata["content_length"] = len(data.content)
        data.processing_metadata["scraping_success"] = "Error" not in data.content
        
        return data
    
    def _scrape_capital_group_article(self, url: str) -> str:
        try:
            logger.info(f"Scraping: {url}")
            result = scrape_with_selenium(url)
            
            if result["status"] == "success":
                # Use the structured content from your scraper
                full_content = result["content"]
                logger.info(f"Scraped {len(full_content)} characters from {url}")
                return full_content
            else:
                logger.warning(f"Scraping failed for {url}: {result['status']}")
                return f"Content unavailable for {url}. Error: {result['status']}"
                
        except Exception as e:
            logger.warning(f"Scraping failed for {url}: {str(e)}")
            return f"Content unavailable for {url}. Error: {str(e)}"
    
    def _analyze_article(self, data: ArticleData) -> dict:
        
        system_prompt = """You are an expert content analyst for Capital X, a premier investment management company with 93 years of experience and $2.8 trillion in assets under management.

Analyze Capital X articles to extract key metadata for social media promotion. Focus on accuracy and alignment with Capital X's brand positioning as a trusted, long-term investment partner."""
        
        user_prompt = f"""Analyze this Capital X article for social media promotion:

URL: {data.url}
Content: {data.content}

Identify any Capital X experts, portfolio managers, economists, or other professionals mentioned in the article. Look for names with titles like "Portfolio Manager", "Senior Economist", "Investment Director", etc.

Extract key information and return ONLY valid JSON (no extra text):
{{
    "title": "Clear, engaging article title suitable for social sharing",
    "target_audience": "individual_investors|financial_advisors|institutional_clients|general_public",
    "content_type": "market_insights|investment_strategy|economic_outlook|educational|company_news|research_report",
    "financial_topics": ["specific financial topic 1", "specific financial topic 2", "specific financial topic 3"],
    "key_insights": ["most compelling insight for social media 1", "most compelling insight for social media 2"],
    "featured_experts": ["Expert Name 1", "Expert Name 2"],
    "expert_titles": ["Portfolio Manager", "Senior Economist"],
    "main_value": "Primary value this article provides to readers"
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=600
            )
            
            result_text = response.choices[0].message.content.strip()
            
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = json.loads(result_text)
            
            logger.info(f"Analysis complete: {result.get('content_type', 'unknown')} for {result.get('target_audience', 'unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"Analysis failed for {data.post_id}: {str(e)}")
            return {
                "title": "Capital X Financial Insights",
                "target_audience": "individual_investors", 
                "content_type": "educational",
                "financial_topics": ["investing", "financial_planning", "market_analysis"],
                "key_insights": ["Expert financial guidance", "Long-term investment strategies"],
                "featured_experts": [],
                "expert_titles": [],
                "main_value": "Professional investment insights from Capital X"
            }
