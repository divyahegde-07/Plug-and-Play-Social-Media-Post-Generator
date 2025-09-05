"""
Data loading utilities
"""

import pandas as pd
import os
import logging
from typing import List, Dict, Any

# Setup logging
logger = logging.getLogger(__name__)


class DataLoader:
    
    @staticmethod
    def load_training_data(file_path: str) -> List[Dict[str, Any]]:
        try:
            if not os.path.exists(file_path):
                logger.error(f"Training file not found: {file_path}")
                return []
            
            df = pd.read_csv(file_path)
            logger.info(f"Loaded {len(df)} training samples from {file_path}")
            
            # Validate required columns
            required_cols = ["postId", "postOriginal", "URL"]
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                logger.error(f"Missing columns in training data: {missing_cols}")
                return []
            
            # Check for article_content column
            has_article_content = "article_content" in df.columns
            if has_article_content:
                logger.info("Found pre-scraped content in column: article_content")
            else:
                logger.warning("No article_content column found in training data")
            
            # Group training data by URL to capture multiple variations per article
            url_groups = {}
            
            for _, row in df.iterrows():
                post_id = str(row["postId"]) if pd.notna(row["postId"]) else f"post_{len(url_groups)}"
                url = str(row["URL"]) if pd.notna(row["URL"]) else ""
                post_original = str(row["postOriginal"]) if pd.notna(row["postOriginal"]) else ""
                
                # Get scraped content from article_content column
                article_content = ""
                if has_article_content and pd.notna(row["article_content"]):
                    article_content = str(row["article_content"])[:2000]  # Limit length
                
                if url and post_original:
                    if url not in url_groups:
                        url_groups[url] = {
                            "url": url,
                            "article_content": article_content,
                            "post_variations": [],
                            "article_summary": article_content[:300] + "..." if len(article_content) > 300 else article_content
                        }
                    
                    # Add this post variation
                    url_groups[url]["post_variations"].append({
                        "post_id": post_id,
                        "post_original": post_original,
                        "post_length": len(post_original),
                        "has_hashtags": "#" in post_original,
                        "has_url": "http" in post_original
                    })
            
            # Convert to training examples format with grouped variations
            training_examples = []
            for url, group_data in url_groups.items():
                training_examples.append({
                    "url": url,
                    "article_content": group_data["article_content"],
                    "article_summary": group_data["article_summary"],
                    "post_variations": group_data["post_variations"],
                    "variation_count": len(group_data["post_variations"]),
                    "has_content": len(group_data["article_content"]) > 50
                })
            
            logger.info(f"Training data statistics:")
            logger.info(f"   - Unique articles: {len(training_examples)}")
            logger.info(f"   - Total post variations: {sum(ex['variation_count'] for ex in training_examples)}")
            logger.info(f"   - Articles with content: {sum(1 for ex in training_examples if ex['has_content'])}")
            logger.info(f"   - Multiple variations: {sum(1 for ex in training_examples if ex['variation_count'] > 1)}")
            
            return training_examples
            
        except Exception as e:
            logger.error(f"Error loading training data: {e}")
            return []
    
    @staticmethod
    def load_test_data(file_path: str) -> List[Dict[str, Any]]:
        """Load test data from test.xlsx"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"Test file not found: {file_path}")
                return []
            
            df = pd.read_excel(file_path)
            logger.info(f"Loaded {len(df)} test articles from {file_path}")
            
            # Validate required columns
            required_cols = ["postId", "URL"]
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                logger.error(f"Missing columns in test data: {missing_cols}")
                return []
            
            test_data = []
            for _, row in df.iterrows():
                post_id = str(row["postId"]) if pd.notna(row["postId"]) else f"test_{len(test_data)}"
                url = str(row["URL"]) if pd.notna(row["URL"]) else ""
                
                if url:  # Only include valid URLs
                    test_data.append({
                        "post_id": post_id,
                        "url": url
                    })
            
            logger.info(f"Test data: {len(test_data)} valid articles to process")
            return test_data
            
        except Exception as e:
            logger.error(f"Error loading test data: {e}")
            return []
