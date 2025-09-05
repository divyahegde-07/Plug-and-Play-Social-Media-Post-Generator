from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class ArticleData:
    post_id: str
    url: str
    title: str = ""
    content: str = ""
    key_points: List[str] = None
    target_audience: str = ""
    content_type: str = ""
    financial_topics: List[str] = None
    platform_requirements: Dict[str, Any] = None
    compliance_notes: List[str] = None
    generated_posts: List[Dict[str, str]] = None
    processing_metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.key_points is None:
            self.key_points = []
        if self.financial_topics is None:
            self.financial_topics = []
        if self.platform_requirements is None:
            self.platform_requirements = {}
        if self.compliance_notes is None:
            self.compliance_notes = []
        if self.generated_posts is None:
            self.generated_posts = []
        if self.processing_metadata is None:
            self.processing_metadata = {}
