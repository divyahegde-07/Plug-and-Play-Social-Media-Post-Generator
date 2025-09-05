'''
This class is the second agent in the pipeline. It is responsible for extracting the social elements from the article.
It extracts the following social elements: Social hooks, Value propositions, Key statistics, Call to actions, Urgency factors, Questions.
'''

import logging
import json
import re
import time
from ..data_structures import ArticleData

logger = logging.getLogger(__name__)


class Agent2_ContentExtractor:
    
    def __init__(self, openai_client, model="gpt-3.5-turbo", config=None):
        self.client = openai_client
        self.model = model
        self.config = config or {}
        self.temperature = self.config.get("temperature", 0.3)  # Default to 0.3
    
    def process(self, data: ArticleData) -> ArticleData:
        logger.info(f"Agent 2: Extracting social elements for {data.post_id}")
        
        start_time = time.time()
        extraction = self._extract_social_elements(data)
        
        # Store extracted elements
        data.key_points = extraction.get("social_hooks", [])
        data.processing_metadata["extraction_data"] = extraction
        data.processing_metadata["agent2_time"] = round(time.time() - start_time, 2)
        
        return data
    
    def _extract_social_elements(self, data: ArticleData) -> dict:
        
        system_prompt = """You are a social media content strategist for Capital X with expertise in financial content marketing. Extract the most engaging, shareable elements that will drive clicks and engagement while maintaining Capital X's professional standards."""
        
        user_prompt = f"""Extract social media elements from this Capital X article:

Article Details:
- Title: {data.title}
- Content Type: {data.content_type}
- Target Audience: {data.target_audience}
- Financial Topics: {', '.join(data.financial_topics)}
- Content Preview: {data.content[:2000]}

Extract and return ONLY valid JSON:
{{
    "social_hooks": ["compelling hook 1", "compelling hook 2", "compelling hook 3"],
    "value_propositions": ["specific benefit 1", "specific benefit 2"],
    "key_statistics": ["notable number/statistic 1", "notable number/statistic 2"],
    "call_to_actions": ["action-oriented CTA 1", "action-oriented CTA 2"],
    "urgency_factors": ["why read this now 1", "why read this now 2"],
    "questions": ["engaging question 1", "engaging question 2"]
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=700
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = json.loads(result_text)
            
            logger.info(f"Extracted {len(result.get('social_hooks', []))} hooks and {len(result.get('value_propositions', []))} value props")
            return result
            
        except Exception as e:
            logger.error(f"Content extraction failed for {data.post_id}: {str(e)}")
            return {
                "social_hooks": [
                    f"Capital X shares insights on {', '.join(data.financial_topics[:2])}",
                    f"What {data.target_audience.replace('_', ' ')} need to know about {data.financial_topics[0] if data.financial_topics else 'investing'}",
                    f"Expert analysis: {data.title}"
                ],
                "value_propositions": [
                    "Expert financial guidance from 93 years of experience",
                    "Insights backed by $2.8 trillion in assets under management"
                ],
                "key_statistics": [],
                "call_to_actions": ["Learn more", "Read the full analysis", "Discover insights"],
                "urgency_factors": ["timely market insights", "current economic environment"],
                "questions": ["How can this impact your portfolio?", "What should investors know?"]
            }
