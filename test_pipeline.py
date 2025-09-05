import sys
import os
import json
import pandas as pd
from pprint import pprint

# Import from src package
from src.pipeline import CapitalGroupPipeline
from src.data_loader import DataLoader


def test_agents():
    
    print("=" * 60)
    print("TESTING CAPITAL X PIPELINE - ALL 5 AGENTS")
    print("=" * 60)
    
    try:
        # Initialize pipeline
        print("\n1. Initializing pipeline...")
        pipeline = CapitalGroupPipeline()
        print("Pipeline initialized successfully!")
        
        # Load test data
        print("\n2. Loading test data...")
        test_data = DataLoader.load_test_data("data/test.xlsx")
        
        if not test_data:
            print("ERROR: No test data found!")
            return
        
        # Test with first 3 articles
        test_articles = test_data[:3]
        print(f"Testing with first {len(test_articles)} articles")
        
        # Collect results for CSV saving
        all_results = []
        
        # Process each article
        for i, article in enumerate(test_articles, 1):
            print(f"\n{'='*50}")
            print(f"TESTING ARTICLE {i}/{len(test_articles)}")
            print(f"Post ID: {article['post_id']}")
            print(f"URL: {article['url']}")
            print(f"{'='*50}")
            
            try:
                # Process article through all 5 agents
                result = pipeline.process_article(article["post_id"], article["url"])
                all_results.append(result)  # Collect for CSV saving
                
                if result["success"]:
                    print(f"\nSUCCESS! Processed in {result['processing_time']}s")
                    
                    # Display Agent1 results (Article Analysis)
                    print(f"\nAGENT 1 RESULTS (Article Analysis):")
                    print(f"  Title: {result['article_metadata']['title']}")
                    print(f"  Content Type: {result['article_metadata']['content_type']}")
                    print(f"  Target Audience: {result['article_metadata']['target_audience']}")
                    print(f"  Financial Topics: {', '.join(result['article_metadata']['financial_topics'])}")
                    
                    # Display Agent2 results (Content Extraction)
                    print(f"\nAGENT 2 RESULTS (Content Extraction):")
                    extraction = result.get('extraction_data', {})
                    if extraction:
                        print(f"  Social Hooks: {len(extraction.get('social_hooks', []))} found")
                        for hook in extraction.get('social_hooks', [])[:2]:  # Show first 2
                            print(f"    - {hook}")
                        
                        print(f"  Value Propositions: {len(extraction.get('value_propositions', []))} found")
                        for vp in extraction.get('value_propositions', []):
                            print(f"    - {vp}")
                        
                        print(f"  Call to Actions: {len(extraction.get('call_to_actions', []))} found")
                        for cta in extraction.get('call_to_actions', []):
                            print(f"    - {cta}")
                    else:
                        print("  No extraction data found")
                    
                    # Display Agent3 results (Platform Adaptation)
                    print(f"\nAGENT 3 RESULTS (Platform Adaptation):")
                    platform_reqs = result.get('platform_requirements', {})
                    if platform_reqs:
                        for platform, specs in platform_reqs.items():
                            print(f"  {platform.upper()}:")
                            print(f"    Character Limit: {specs.get('character_limit', 'N/A')}")
                            print(f"    Tone: {specs.get('tone', 'N/A')}")
                            print(f"    Hashtag Count: {specs.get('hashtag_count', 'N/A')}")
                            strategies = specs.get('variation_strategies', [])
                            print(f"    Variation Strategies: {', '.join(strategies[:3])}...")
                    else:
                        print("  No platform requirements found")
                    
                    # Display Agent4 results (Compliance)
                    print(f"\nAGENT 4 RESULTS (Compliance):")
                    compliance_notes = result.get('compliance_notes', [])
                    if compliance_notes:
                        print(f"  Compliance Requirements: {len(compliance_notes)} found")
                        for note in compliance_notes[:3]:  # Show first 3
                            print(f"    - {note}")
                    else:
                        print("  No compliance requirements found")
                    
                    # Show compliance metadata
                    metadata = result.get('processing_metadata', {})
                    safe_language = metadata.get('compliance_safe_language', [])
                    if safe_language:
                        print(f"  Safe Language Examples: {', '.join(safe_language[:3])}")
                    
                    # Display Agent5 results (Post Generation)
                    print(f"\nAGENT 5 RESULTS (Post Generation):")
                    posts = result.get('posts', [])
                    if posts:
                        print(f"  Generated Posts: {len(posts)} total")
                        platform_counts = {}
                        for post in posts:
                            platform = post.get('platform', 'unknown')
                            platform_counts[platform] = platform_counts.get(platform, 0) + 1
                        
                        for platform, count in platform_counts.items():
                            print(f"    {platform.upper()}: {count} variations")
                        
                        # Show sample posts
                        print(f"\n  Sample Generated Posts:")
                        for post in posts[:2]:  # Show first 2 posts
                            platform = post.get('platform', 'unknown')
                            variation = post.get('variation', 0)
                            content = post.get('post_content', '')[:100] + "..." if len(post.get('post_content', '')) > 100 else post.get('post_content', '')
                            char_count = post.get('character_count', 0)
                            within_limit = post.get('within_limit', False)
                            print(f"    {platform.upper()} Var {variation}: {content}")
                            print(f"      Length: {char_count} chars, Within limit: {within_limit}")
                    else:
                        print("  No posts generated")
                    
                    # Display processing metadata
                    print(f"\nPROCESSING METADATA:")
                    metadata = result.get('processing_metadata', {})
                    print(f"  Agent1 Time: {metadata.get('agent1_time', 'N/A')}s")
                    print(f"  Agent2 Time: {metadata.get('agent2_time', 'N/A')}s")
                    print(f"  Agent3 Time: {metadata.get('agent3_time', 'N/A')}s")
                    print(f"  Agent4 Time: {metadata.get('agent4_time', 'N/A')}s")
                    print(f"  Agent5 Time: {metadata.get('agent5_time', 'N/A')}s")
                    print(f"  Content Length: {metadata.get('content_length', 'N/A')} chars")
                    print(f"  Scraping Success: {metadata.get('scraping_success', 'N/A')}")
                    print(f"  Target Platforms: {', '.join(metadata.get('target_platforms', []))}")
                    print(f"  Total Variations: {metadata.get('total_variations', 'N/A')}")
                    
                else:
                    print(f"\nFAILED! Error: {result.get('error', 'Unknown error')}")
                    print(f"Processing time: {result.get('processing_time', 'N/A')}s")
                
            except Exception as e:
                print(f"\nERROR processing article {i}: {str(e)}")
                continue
        
        print(f"\n{'='*60}")
        print("TESTING COMPLETE!")
        print(f"{'='*60}")
        
        # Save results to CSV
        if 'pipeline' in locals() and 'all_results' in locals():
            try:
                # Save to CSV
                csv_file = pipeline.save_results_csv(all_results,'results_test.csv')
                print(f"\nResults saved to: {csv_file}")
                
            except Exception as e:
                print(f"Error saving results: {str(e)}")
        
    except Exception as e:
        print(f"PIPELINE INITIALIZATION FAILED: {str(e)}")
        print("\nTroubleshooting tips:")
        print("1. Check your OpenAI API key in .env file")
        print("2. Verify data/test.xlsx exists")
        print("3. Ensure you're in the project root directory")
        return

if __name__ == "__main__":
    test_agents()
