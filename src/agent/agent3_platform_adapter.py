'''
This class is the third agent in the pipeline. It is responsible for adapting the content to the platform.
It adapts the content to the platform by adjusting the character limit, optimal length, tone, hashtag count, hashtag strategy, cta style, format preference, audience approach, and variation strategies.
'''

import logging
import time
from typing import Dict, Any, List
from ..data_structures import ArticleData

logger = logging.getLogger(__name__)


class Agent3_PlatformAdapter:
    
    def __init__(self, config=None):
        self.config = config or {}
        self.platforms = self.config.get("platforms", ["linkedin", "twitter"])
    
    def process(self, data: ArticleData) -> ArticleData:
        logger.info(f"Agent 3: Adapting for platforms {self.platforms}")
        
        start_time = time.time()
        platform_specs = {}
        
        for platform in self.platforms:
            specs = self._get_platform_specs(data, platform)
            platform_specs[platform] = specs
        
        data.platform_requirements = platform_specs
        data.processing_metadata["agent3_time"] = round(time.time() - start_time, 2)
        data.processing_metadata["target_platforms"] = self.platforms
        
        return data
    
    def _get_platform_specs(self, data: ArticleData, platform: str) -> Dict[str, Any]:
        
        # Base platform configurations
        platform_configs = {
            "linkedin": {
                "character_limit": 3000,
                "optimal_length": "250-500 characters",
                "tone": "professional and authoritative",
                "hashtag_count": "3-5",
                "hashtag_strategy": "industry-specific hashtags",
                "cta_style": "professional invitation to read",
                "format_preference": "insight-driven with professional context",
                "audience_approach": "thought leadership and expertise demonstration",
                "variation_strategies": [
                    "thought_leadership",  
                    "question_driven",     
                    "data_focused",        
                    "story_narrative",     
                    "actionable_tips"      
                ]
            },
            "twitter": {
                "character_limit": 280,
                "optimal_length": "200-250 characters", 
                "tone": "accessible but professional",
                "hashtag_count": "2-3",
                "hashtag_strategy": "broader reach hashtags",
                "cta_style": "direct and action-oriented",
                "format_preference": "concise with strong hook or question",
                "audience_approach": "immediate value and accessibility",
                "variation_strategies": [
                    "hook_based",          
                    "thread_starter",      
                    "contrarian_take",     
                    "quick_insight",       
                    "trending_format"      
                ]
            }
        }
        
        base_specs = platform_configs.get(platform, platform_configs["linkedin"])
        
        content_adaptations = {
            "market_insights": {
                "linkedin": "Position as expert market analysis with professional perspective",
                "twitter": "Lead with key data point or surprising insight"
            },
            "educational": {
                "linkedin": "Frame as professional development and learning opportunity", 
                "twitter": "Make complex concepts accessible and actionable"
            },
            "investment_strategy": {
                "linkedin": "Emphasize strategic thinking and long-term approach",
                "twitter": "Highlight practical strategy insight or principle"
            },
            "economic_outlook": {
                "linkedin": "Position as thought leadership on economic trends",
                "twitter": "Share key economic insight with immediate relevance"
            }
        }
        
        if data.content_type in content_adaptations:
            base_specs["content_approach"] = content_adaptations[data.content_type][platform]
        else:
            base_specs["content_approach"] = "Provide valuable insights while building trust in Capital X expertise"
        
        return base_specs
