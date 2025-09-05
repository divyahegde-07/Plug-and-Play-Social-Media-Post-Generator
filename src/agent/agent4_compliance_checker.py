'''
This class is the fourth agent in the pipeline. It is responsible for checking the compliance of the content.
It checks the compliance of the content by checking the requirements, flags, safe language, avoid phrases, and required disclaimers.
'''

import logging
import json
import re
import time
from typing import Dict, Any
from ..data_structures import ArticleData

logger = logging.getLogger(__name__)


class Agent4_ComplianceChecker:
    
    def __init__(self, openai_client, model="gpt-3.5-turbo", config=None):
        self.client = openai_client
        self.model = model
        self.config = config or {}
        self.temperature = self.config.get("temperature", 0.1)  
    
    def process(self, data: ArticleData) -> ArticleData:
        logger.info(f"Agent 4: Checking compliance for {data.post_id}")
        
        start_time = time.time()
        compliance_analysis = self._check_compliance(data)
        
        data.compliance_notes = compliance_analysis.get("requirements", [])
        data.processing_metadata["agent4_time"] = round(time.time() - start_time, 2)
        data.processing_metadata["compliance_flags"] = compliance_analysis.get("flags", [])
        data.processing_metadata["compliance_safe_language"] = compliance_analysis.get("safe_language", [])
        
        return data
    
    def _check_compliance(self, data: ArticleData) -> Dict[str, Any]:
        
        system_prompt = """You are a compliance officer for Capital X, ensuring social media posts meet financial services regulations including FINRA, SEC, and investment company advertising rules. 

Focus on practical compliance for social media promotion of investment content."""
        
        user_prompt = f"""Review this Capital X content for social media compliance:

Content Analysis:
- Content Type: {data.content_type}
- Target Audience: {data.target_audience}
- Financial Topics: {', '.join(data.financial_topics)}
- Key Points: {', '.join(data.key_points)}
- Article Title: {data.title}

Identify compliance requirements and return ONLY valid JSON:
{{
    "requirements": ["specific compliance requirement 1", "specific compliance requirement 2"],
    "flags": ["potential issue to watch 1", "potential issue to watch 2"],
    "safe_language": ["compliant phrasing 1", "compliant phrasing 2"],
    "avoid_phrases": ["risky phrase 1", "risky phrase 2"],
    "required_disclaimers": ["disclaimer 1", "disclaimer 2"]
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = json.loads(result_text)
            
            logger.info(f"Compliance review complete: {len(result.get('requirements', []))} requirements identified")
            return result
            
        except Exception as e:
            logger.error(f"Compliance check failed for {data.post_id}: {str(e)}")
            return {
                "requirements": [
                    "Avoid guarantees or performance promises", 
                    "Maintain professional, educational tone",
                    "Use educational language only"
                ],
                "flags": [],
                "safe_language": [
                    "may help you", "consider exploring", "potential opportunity", 
                    "designed to help", "aimed at supporting"
                ],
                "avoid_phrases": [
                    "guaranteed", "risk-free", "always profitable", "sure thing", 
                    "can't lose", "promise returns"
                ],
                "required_disclaimers": []
            }
