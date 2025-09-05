'''
This class is the pipeline class. It is responsible for running the pipeline.
It runs the pipeline by running the agents in the order of the pipeline.
'''

import pandas as pd
import openai
import yaml
import os
from typing import List, Dict, Any
import time
import logging
from dotenv import load_dotenv

# Import our modules
from .data_structures import ArticleData
from .data_loader import DataLoader
from .agent import Agent1_ArticleAnalyzer, Agent2_ContentExtractor, Agent3_PlatformAdapter, Agent4_ComplianceChecker, Agent5_PostGenerator

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CapitalGroupPipeline:
    
    def __init__(self, config_path: str = "config/config.yaml"):
        # Load environment variables from .env file
        load_dotenv()
        
        self.config = self._load_config(config_path)
        
        # Initialize OpenAI client
        api_key = self.config["openai"]["api_key"]
        if api_key.startswith("${"):
            # Load from environment variable
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY environment variable or update config.yaml")
        
        self.client = openai.OpenAI(api_key=api_key)
        
        # Load training examples
        self.training_examples = DataLoader.load_training_data(self.config["data"]["train_path"])
        
        # Initialize agents (all 5 agents)
        self.agent1 = Agent1_ArticleAnalyzer(
            self.client, 
            model=self.config["models"]["analysis_model"],
            config=self.config.get("agents", {}).get("agent1_scraping", {})
        )
        self.agent2 = Agent2_ContentExtractor(
            self.client, 
            model=self.config["models"]["analysis_model"],
            config=self.config.get("agents", {}).get("agent2_extraction", {})
        )
        self.agent3 = Agent3_PlatformAdapter(config=self.config)  
        self.agent4 = Agent4_ComplianceChecker(
            self.client, 
            model=self.config["models"]["analysis_model"],
            config=self.config.get("agents", {}).get("agent4_compliance", {})
        )
        self.agent5 = Agent5_PostGenerator(
            self.client, 
            model=self.config["models"]["generation_model"],
            training_examples=self.training_examples,
            config=self.config.get("agents", {}).get("agent5_generation", {})
        )
        
        logger.info(f"Pipeline initialized with {len(self.training_examples)} training examples")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {config_path}")
            return config
        except Exception as e:
            logger.warning(f"Could not load config from {config_path}, using defaults: {e}")
            # Default configuration
            return {
                "openai": {"api_key": os.getenv("OPENAI_API_KEY", "")},
                "data": {
                    "train_path": "data/train.xlsx",
                    "test_path": "data/test.xlsx",
                    "output_path": "data/output/"
                },
                "models": {
                    "analysis_model": "gpt-3.5-turbo",
                    "generation_model": "gpt-4"
                },
                "platforms": ["linkedin", "twitter"],
                "processing": {
                    "batch_size": 5,
                    "rate_limit_delay": 1.5
                }
            }
    
    def process_article(self, post_id: str, url: str) -> Dict[str, Any]:
        
        start_time = time.time()
        logger.info(f"Processing article {post_id}")
        
        # Initialize data
        data = ArticleData(post_id=post_id, url=url)
        
        try:
            # Execute agent pipeline (all 5 agents)
            data = self.agent1.process(data)
            data = self.agent2.process(data)
            data = self.agent3.process(data)
            data = self.agent4.process(data)
            data = self.agent5.process(data)
            
            # Calculate total processing time
            total_time = round(time.time() - start_time, 2)
            data.processing_metadata["total_processing_time"] = total_time
            
            logger.info(f"Completed {post_id} in {total_time}s - Generated {len(data.generated_posts)} posts")
            
            return {
                "success": True,
                "post_id": post_id,
                "url": url,
                "processing_time": total_time,
                "article_metadata": {
                    "title": data.title,
                    "content_type": data.content_type,
                    "target_audience": data.target_audience,
                    "financial_topics": data.financial_topics
                },
                "key_points": data.key_points,
                "extraction_data": data.processing_metadata.get("extraction_data", {}),
                "platform_requirements": data.platform_requirements,
                "compliance_notes": data.compliance_notes,
                "posts": data.generated_posts,
                "processing_metadata": data.processing_metadata
            }
            
        except Exception as e:
            logger.error(f"Pipeline failed for {post_id}: {str(e)}")
            return {
                "success": False,
                "post_id": post_id,
                "url": url,
                "error": str(e),
                "processing_time": round(time.time() - start_time, 2)
            }
    
    def format_results_csv(self, results: List[Dict]) -> pd.DataFrame:
        
        csv_data = []
        
        for result in results:
            if result["success"] and "posts" in result:
                post_id = result["post_id"]
                post_url = result["url"]
                
                # Each post variation gets its own row
                for post_data in result["posts"]:
                    csv_data.append({
                        "postId": post_id,
                        "posturl": post_url,
                        "platform_type": post_data["platform"],
                        "generated_post": post_data["post_content"]
                    })
        
        return pd.DataFrame(csv_data)
    
    def save_results_csv(self, results: List[Dict], filename: str = "results.csv"):
        
        # Use output directory from config
        output_dir = self.config["data"]["output_path"]
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, filename)
        df = self.format_results_csv(results)
        df.to_csv(filepath, index=False)
        logger.info(f"Saved {len(df)} post variations to {filepath}")
        return filepath
