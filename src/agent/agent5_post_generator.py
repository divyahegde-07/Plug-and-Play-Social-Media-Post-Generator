'''
This class is the fifth agent in the pipeline. It is responsible for generating the post.
It generates the post by using the training examples, the article data, and the platform requirements.
'''

import logging
import json
import re
import time
from typing import List, Dict, Any
from ..data_structures import ArticleData

logger = logging.getLogger(__name__)


class Agent5_PostGenerator:
    
    def __init__(self, openai_client, model="gpt-4", training_examples=None, config=None):
        self.client = openai_client
        self.model = model
        self.training_examples = training_examples or []
        self.config = config or {}
        self.temperature = self.config.get("temperature", 0.8) 
        self.disclosure_url = self.config.get("disclosure_url", "https://bit.ly/2JzEDWl")  
    
    def process(self, data: ArticleData) -> ArticleData:
        logger.info(f"Agent 5: Generating posts for {data.post_id}")
        
        start_time = time.time()
        all_variations = []
        
        for platform in data.platform_requirements.keys():
            platform_posts = self._generate_platform_posts(data, platform)
            all_variations.extend(platform_posts)
        
        data.generated_posts = all_variations
        data.processing_metadata["agent5_time"] = round(time.time() - start_time, 2)
        data.processing_metadata["total_variations"] = len(all_variations)
        
        return data
    
    def _generate_platform_posts(self, data: ArticleData, platform: str) -> List[Dict[str, str]]:
        
        # Select best examples for this context
        relevant_examples = self._select_relevant_examples(data, platform)
        
        system_prompt = f"""You are Capital X's expert {platform} content creator. You create engaging, compliant financial social media content that drives clicks and builds trust in Capital X's expertise.

Capital X Brand Context:
- 93-year-old investment management firm with deep expertise
- $2.8 trillion in assets under management
- Focus on long-term investing and helping clients achieve financial goals
- Professional, trustworthy, educational brand voice
- Commitment to putting clients first"""
        
        platform_req = data.platform_requirements[platform]
        extraction_data = data.processing_metadata.get("extraction_data", {})
        
        user_prompt = f"""LEARN FROM THESE SUCCESSFUL CAPITAL X POSTS:

{self._format_examples(relevant_examples)}

CURRENT GENERATION TASK:
Platform: {platform.upper()}
Character Limit: {platform_req['character_limit']} (stay within this!)
Optimal Length: {platform_req['optimal_length']}
Tone: {platform_req['tone']}
Content Approach: {platform_req['content_approach']}

ARTICLE TO PROMOTE:
Title: {data.title}
Article URL: {data.url}
Content Type: {data.content_type}
Target Audience: {data.target_audience}
Financial Topics: {', '.join(data.financial_topics)}
Featured Experts: {', '.join(data.processing_metadata.get('featured_experts', []))}
Expert Titles: {', '.join(data.processing_metadata.get('expert_titles', []))}

CONTENT ELEMENTS TO USE:
Hooks: {', '.join(data.key_points[:3])}
Value Props: {', '.join(extraction_data.get('value_propositions', [])[:2])}
Key Stats: {', '.join(extraction_data.get('key_statistics', [])[:2])}
CTAs: {', '.join(extraction_data.get('call_to_actions', [])[:2])}
Questions: {', '.join(extraction_data.get('questions', [])[:2])}

COMPLIANCE REQUIREMENTS:
Must Include: {', '.join(data.compliance_notes)}
Safe Language: {', '.join(data.processing_metadata.get('compliance_safe_language', [])[:3])}
Avoid: {', '.join(data.processing_metadata.get('compliance_flags', []))}

TASK: Generate exactly 2 distinct, engaging post variations that:
1. Follow the successful patterns from the examples above
2. Stay within {platform_req['character_limit']} character limit
3. Include {platform_req['hashtag_count']} relevant hashtags (choose appropriate financial/investment hashtags)
4. Drive clicks to the article with compelling value proposition
5. Include the actual Article URL ({data.url}) - do NOT use placeholders like "[link]" or "[Article Link]" if you're asking users to read the article.
6. Maintain Capital X's professional, trustworthy brand voice
7. Avoid generic compliance statements like "does not guarantee future results" - keep posts engaging and natural
8. Use different approaches: hook-based, question-based, insight-based, etc.
9. Create variety in expert usage:
   - Variation 1: When experts are featured, highlight them with credentials (e.g., "[Expert Name], [Title], shares insights...")
   - Variation 2: Focus on content insights without mentioning expert names (for broader appeal)

Return exactly 2 complete, ready-to-post variations:

1. [Complete {platform} post variation 1]

2. [Complete {platform} post variation 2]"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=1500
            )
            
            variations = self._parse_variations(response.choices[0].message.content)
            
            # Format with metadata for submission
            formatted_posts = []
            for i, post in enumerate(variations):
                cleaned_post = self._fix_text_encoding(post.strip())
                
                # Add disclosure URL if compliance mentions disclosures and not already present
                if self._requires_disclosure(data):
                    if not self._has_disclosure_url(cleaned_post):
                        cleaned_post += f" Important disclosures: {self.disclosure_url}"
                
                formatted_posts.append({
                    "platform": platform,
                    "variation": i + 1,
                    "post_content": cleaned_post,
                    "character_count": len(cleaned_post),
                    "url": data.url,
                    "within_limit": len(cleaned_post) <= platform_req["character_limit"]
                })
            
            # Log results
            successful_posts = [p for p in formatted_posts if p["within_limit"]]
            logger.info(f"Generated {len(successful_posts)}/{len(formatted_posts)} valid posts for {platform}")
            
            return formatted_posts
            
        except Exception as e:
            logger.error(f"Post generation failed for {platform}: {str(e)}")
            # Fallback posts
            fallback_posts = []
            for i in range(1):  # Generate 1 fallback post
                if platform == "linkedin":
                    post = f"Capital X shares valuable insights on {', '.join(data.financial_topics[:2])}. Discover expert analysis that can help guide your investment decisions. {data.url} #Investing #FinancialPlanning"
                else:  # twitter
                    post = f"New insights from Capital X on {data.financial_topics[0] if data.financial_topics else 'investing'}. {data.url} #Investing"
                
                fallback_posts.append({
                    "platform": platform,
                    "variation": i + 1,
                    "post_content": post,
                    "character_count": len(post),
                    "url": data.url,
                    "within_limit": len(post) <= (3000 if platform == "linkedin" else 280)
                })
            
            return fallback_posts
    
    def _select_relevant_examples(self, data: ArticleData, platform: str) -> List[Dict]:
        if not self.training_examples:
            logger.warning("No training examples available for few-shot prompting")
            return []
        
        # Score articles for relevance
        scored_examples = []
        
        for example in self.training_examples:
            score = 0
            article_content = example.get("article_content", "").lower()
            article_summary = example.get("article_summary", "").lower()
            post_variations = example.get("post_variations", [])
            
            # Prefer articles with content and multiple variations
            if example.get("has_content", False):
                score += 5
            if example.get("variation_count", 0) > 1:
                score += 3
            
            # Topic relevance - check article content and post variations
            for topic in data.financial_topics:
                topic_lower = topic.lower()
                if topic_lower in article_content or topic_lower in article_summary:
                    score += 4
                # Also check post variations for topic relevance
                for variation in post_variations:
                    post_text = variation.get("post_original", "").lower()
                    if topic_lower in post_text:
                        score += 2
                        break
            
            # Content type matching
            content_keywords = {
                "market_insights": ["market", "insights", "analysis", "trends"],
                "investment_strategy": ["strategy", "investment", "portfolio", "approach"],
                "economic_outlook": ["economic", "outlook", "forecast", "economy"],
                "educational": ["guide", "understanding", "basics", "learn"]
            }
            
            if data.content_type in content_keywords:
                for keyword in content_keywords[data.content_type]:
                    if keyword in article_content or keyword in article_summary:
                        score += 2
            
            # Quality indicators
            if len(post_variations) >= 2:  # Multiple human examples
                score += 2
            if len(article_content) > 200:  # Substantial article content
                score += 1
            
            scored_examples.append((score, example))
        
        # Sort by score and return top examples
        best_examples = sorted(scored_examples, key=lambda x: x[0], reverse=True)[:4]  # Top 4 articles
        selected = [example for _, example in best_examples]
        
        # Ensure minimum examples if scoring didn't work well
        if len(selected) < 2 and len(self.training_examples) >= 2:
            # Fallback to articles with content or multiple variations
            fallback = [ex for ex in self.training_examples if ex.get("has_content") or ex.get("variation_count", 0) > 1]
            if fallback:
                selected = fallback[:4]
            else:
                selected = self.training_examples[:4]
        
        logger.info(f"Selected {len(selected)} relevant examples for {platform}")
        logger.info(f"   - With content: {sum(1 for ex in selected if ex.get('has_content', False))}")
        logger.info(f"   - Multiple variations: {sum(1 for ex in selected if ex.get('variation_count', 0) > 1)}")
        
        return selected
    
    def _format_examples(self, examples: List[Dict]) -> str:
        """Format examples showing article content + multiple human post variations"""
        if not examples:
            return "No training examples available - follow Capital X professional standards."
        
        formatted_examples = []
        
        for i, example in enumerate(examples[:3]):  # Limit to 3 examples for context
            # Get article information
            url = example.get("url", "")
            domain = url.split('/')[2] if '/' in url and len(url.split('/')) > 2 else "capitalgroup.com"
            article_content = example.get("article_content", "")
            article_summary = example.get("article_summary", "")
            
            # Determine article description
            if article_content and len(article_content) > 100:
                article_desc = f"Article Content: {article_summary}"
            elif article_summary:
                article_desc = f"Article Summary: {article_summary}"
            else:
                article_desc = f"Financial article from {domain}"
            
            # Get post variations
            post_variations = example.get("post_variations", [])
            
            # Format the example
            example_text = f"Few-shot Example {i+1}:\nArticle: {article_desc}\n"
            
            # Add all human post variations for this article
            if post_variations:
                for j, variation in enumerate(post_variations[:3]):  # Max 3 variations per example
                    post_text = variation.get("post_original", "")
                    example_text += f"\nHuman Post {j+1}: {post_text}"
            else:
                # Fallback if no variations structure
                example_text += f"\nHuman Post 1: Professional financial insights from Capital X"
            
            formatted_examples.append(example_text)
        
        result = "\n\n".join(formatted_examples)
        
        # Log what we're showing
        logger.info(f"Formatted {len(formatted_examples)} few-shot examples:")
        for i, ex in enumerate(examples[:4]):
            var_count = len(ex.get("post_variations", []))
            has_content = ex.get("has_content", False)
            logger.info(f"   Example {i+1}: {var_count} variations, Content: {has_content}")
        
        return result
    
    def _parse_variations(self, response: str) -> List[str]:
        
        # Split by numbered format
        variations = re.split(r'\n\s*\d+\.\s*', response.strip())
        
        cleaned_variations = []
        for var in variations:
            # Clean up each variation
            cleaned = var.strip()
            
            # Remove any residual numbering
            cleaned = re.sub(r'^\d+\.\s*', '', cleaned)
            cleaned = re.sub(r'^Post \d+:\s*', '', cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r'^Variation \d+:\s*', '', cleaned, flags=re.IGNORECASE)
            
            # Remove any markdown formatting
            cleaned = re.sub(r'\*\*(.*?)\*\*', r'\1', cleaned)  # Remove bold
            cleaned = re.sub(r'\*(.*?)\*', r'\1', cleaned)      # Remove italic
            
            # Only include substantial posts
            if len(cleaned) > 50:  # Minimum viable social media post
                cleaned_variations.append(cleaned)
        
        # Ensure we have exactly 2 variations
        if len(cleaned_variations) > 2:
            cleaned_variations = cleaned_variations[:2]
        elif len(cleaned_variations) < 2:
            # Pad with variations of the last good post
            while len(cleaned_variations) < 2 and len(cleaned_variations) > 0:
                base_post = cleaned_variations[-1]
                # Simple modification to create variation
                if "Discover" not in base_post and "Learn" in base_post:
                    modified = base_post.replace("Learn", "Discover", 1)
                elif "insights" in base_post.lower():
                    modified = base_post.replace("insights", "analysis", 1)
                else:
                    modified = base_post  # Keep original if can't modify
                
                if modified not in cleaned_variations:
                    cleaned_variations.append(modified)
                else:
                    break
        
        return cleaned_variations
    
    def _requires_disclosure(self, data: ArticleData) -> bool:
        """Check if compliance requirements mention disclosures"""
        
        disclosure_keywords = [
            "disclosure", "disclosures", "disclaimer", "disclaimers", 
            "risk disclosure", "past performance", "results", "guarantee"
        ]
        
        # Check compliance notes
        compliance_notes = data.compliance_notes or []
        for note in compliance_notes:
            note_lower = note.lower()
            if any(keyword in note_lower for keyword in disclosure_keywords):
                return True
        
        # Check compliance metadata
        compliance_metadata = data.processing_metadata.get("compliance_flags", [])
        for flag in compliance_metadata:
            flag_lower = flag.lower()
            if any(keyword in flag_lower for keyword in disclosure_keywords):
                return True
        
        return False
    
    def _has_disclosure_url(self, post_text: str) -> bool:
        post_lower = post_text.lower()
        
        # Check for the specific URL (both short and full versions)
        disclosure_short = self.disclosure_url.replace("https://", "").replace("http://", "")
        if disclosure_short in post_lower or self.disclosure_url.lower() in post_lower:
            return True
            
        # Check for disclosure keywords that suggest disclosure is already present
        disclosure_patterns = [
            "important disclosures",
            "disclosures:",
            "disclaimer:",
            "past performance",
            "does not guarantee",
            "important information"
        ]
        
        return any(pattern in post_lower for pattern in disclosure_patterns)
    
    def _fix_text_encoding(self, text: str) -> str:
        if not text:
            return text
                
        encoding_fixes = {
            # Smart quotes and apostrophes
            '‚Äô': "'",  # Mangled apostrophe
            '‚Äú': '"',  # Mangled opening quote
            '‚Äù': '"',  # Mangled closing quote
            'â€™': "'",  # Another apostrophe encoding
            'â€œ': '"',  # Opening quote
            'â€': '"',   # Closing quote
            'â€¦': '...',  # Ellipsis
            'â€"': '-',   # Em dash
            'â€"': '--',  # En dash
            # Other common issues
            'Â ': ' ',    # Non-breaking space
            'Â': '',      # Stray Â character
            'â€¢': '•',   # Bullet point
            'â„¢': '™',   # Trademark
            'Â®': '®',    # Registered trademark
        }
        
        # Apply fixes
        for bad_encoding, correct_char in encoding_fixes.items():
            text = text.replace(bad_encoding, correct_char)
        
        # Additional cleanup
        text = re.sub(r'â€[^\s]{1,3}', '', text)  # Remove other â€ combinations
        text = re.sub(r'Â[^\s]', '', text)        # Remove other Â combinations
        text = re.sub(r'\s+', ' ', text)          # Normalize whitespace
        
        return text.strip()
