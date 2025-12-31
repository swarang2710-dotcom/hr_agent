"""
FAQ Chatbot Model using DistilBERT + Retrieval

Uses DistilBERT for intent classification and semantic retrieval,
separate from the T5-based question recommender to avoid weight mixing.
"""
import os
import json
import torch
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from sentence_transformers import SentenceTransformer
import faiss

# Determine device
def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")

DEVICE = get_device()


@dataclass
class FAQResponse:
    """Response from the FAQ chatbot."""
    answer: str
    confidence: float
    sources: List[str]
    intent: Optional[str] = None
    guardrail_triggered: bool = False


class FAQChatbot:
    """
    FAQ Chatbot using semantic retrieval with sentence-transformers.
    
    Separate from the T5-based question recommender to avoid checkpoint conflicts.
    Uses:
    - all-MiniLM-L6-v2 for embeddings
    - FAISS for similarity search
    - Rule-based guardrails
    """
    
    # Topics blocked by guardrails
    BLOCKED_TOPICS = [
        "salary negotiation", "confidential", "trade secret",
        "lawsuit", "legal action", "discrimination complaint",
        "personal information", "private data", "ssn", "social security",
        "bank account", "credit card", "password"
    ]
    
    # HR-related keywords for topic detection
    HR_KEYWORDS = [
        "leave", "vacation", "pto", "sick", "holiday",
        "benefits", "insurance", "health", "dental", "vision",
        "401k", "retirement", "pension",
        "policy", "policies", "handbook",
        "onboarding", "training", "orientation",
        "performance", "review", "appraisal",
        "payroll", "salary", "compensation",
        "remote", "work from home", "wfh",
        "dress code", "attendance", "hours"
    ]
    
    def __init__(
        self,
        embedding_model: str = "all-MiniLM-L6-v2",
        faq_data_path: Optional[str] = None
    ):
        """Initialize the FAQ chatbot."""
        print(f"🤖 Initializing FAQ Chatbot on {DEVICE}...")
        
        # Load embedding model
        self.embedding_model = SentenceTransformer(embedding_model, device=str(DEVICE))
        
        # Initialize FAQ storage
        self.faqs: List[Dict] = []
        self.faq_embeddings: Optional[np.ndarray] = None
        self.index: Optional[faiss.IndexFlatIP] = None
        
        # Load FAQ data if provided
        if faq_data_path and os.path.exists(faq_data_path):
            self.load_faqs(faq_data_path)
        else:
            self._load_default_faqs()
        
        print(f"✅ FAQ Chatbot initialized with {len(self.faqs)} FAQs")
    
    def _load_default_faqs(self):
        """Load default FAQ data."""
        default_faqs = [
            {
                "topic": "Leave Policy",
                "question": "How many vacation days do I get?",
                "answer": "Full-time employees receive 15 days of paid vacation annually, which increases to 20 days after 5 years of service. Vacation days accrue monthly and can be carried over up to 5 days to the next year."
            },
            {
                "topic": "Leave Policy",
                "question": "How do I apply for sick leave?",
                "answer": "To apply for sick leave, submit a request through the HR portal or email your manager. For absences of 3+ days, a medical certificate is required. You have 10 sick days per year."
            },
            {
                "topic": "Leave Policy",
                "question": "What is the maternity/paternity leave policy?",
                "answer": "We offer 16 weeks of paid maternity leave and 8 weeks of paid paternity leave. Additional unpaid leave can be requested. Notify HR at least 30 days before the expected leave date."
            },
            {
                "topic": "Benefits",
                "question": "What health insurance options are available?",
                "answer": "We offer three health insurance plans: Basic (individual coverage), Standard (individual + spouse), and Premium (family coverage). The company covers 80% of premiums. Open enrollment is in November."
            },
            {
                "topic": "Benefits",
                "question": "How does the 401k matching work?",
                "answer": "The company matches 100% of your contributions up to 4% of your salary, and 50% of the next 2%. You're immediately vested in your contributions; company match vests over 4 years."
            },
            {
                "topic": "Remote Work",
                "question": "What is the work from home policy?",
                "answer": "Employees can work from home up to 3 days per week with manager approval. Core hours are 10 AM - 3 PM when you should be available. Submit WFH requests through the HR portal."
            },
            {
                "topic": "Remote Work",
                "question": "Can I work remotely full-time?",
                "answer": "Full-time remote work requires VP approval and depends on role requirements. Submit a formal request to HR with business justification. Most roles require at least 2 office days per week."
            },
            {
                "topic": "Performance",
                "question": "How do performance reviews work?",
                "answer": "Performance reviews occur twice yearly in June and December. You'll complete a self-assessment, receive peer feedback, and have a 1-on-1 with your manager. Reviews influence raises and promotions."
            },
            {
                "topic": "Performance",
                "question": "How are promotions decided?",
                "answer": "Promotions are based on performance reviews, skill development, and business needs. Discuss career goals with your manager during reviews. The promotion cycle runs in Q1 and Q3."
            },
            {
                "topic": "Onboarding",
                "question": "What does the onboarding process include?",
                "answer": "Onboarding includes: Day 1 orientation, IT setup, HR paperwork, team introductions, assigned buddy/mentor, 30-60-90 day goals, and weekly check-ins during your first month."
            },
            {
                "topic": "Policies",
                "question": "What is the dress code?",
                "answer": "We have a business casual dress code. Jeans are acceptable if clean and without rips. Client-facing meetings may require business professional attire. Fridays are casual dress days."
            },
            {
                "topic": "Policies",
                "question": "What are the core working hours?",
                "answer": "Core hours are 10 AM to 3 PM when all employees should be available. Outside of core hours, you can flex your schedule to complete your 40 hours weekly. Overtime requires pre-approval."
            },
            {
                "topic": "Training",
                "question": "What learning and development opportunities exist?",
                "answer": "We offer: $2,000 annual learning stipend, LinkedIn Learning access, internal training programs, conference attendance budget, and tuition reimbursement up to $5,000/year for approved programs."
            },
            {
                "topic": "Leave Policy",
                "question": "How do I request time off?",
                "answer": "Request time off through the HR portal at least 2 weeks in advance for vacation. Click 'Time Off' > 'New Request', select dates and type, then submit. Your manager will approve/deny within 3 business days."
            },
            {
                "topic": "Benefits",
                "question": "When does health insurance coverage start?",
                "answer": "Health insurance coverage begins on the first of the month following your start date. If you start on the 1st of a month, coverage begins immediately. Dependents can be added within 30 days of hire."
            }
        ]
        
        self.faqs = default_faqs
        self._build_index()
    
    def load_faqs(self, path: str):
        """Load FAQs from a JSON file."""
        with open(path, 'r') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            self.faqs = data
        elif isinstance(data, dict) and 'faqs' in data:
            self.faqs = data['faqs']
        
        self._build_index()
    
    def _build_index(self):
        """Build FAISS index from FAQ questions."""
        if not self.faqs:
            return
        
        # Combine question and topic for better matching
        texts = [f"{faq['topic']}: {faq['question']}" for faq in self.faqs]
        
        # Generate embeddings
        self.faq_embeddings = self.embedding_model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        
        # Build FAISS index
        dimension = self.faq_embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(self.faq_embeddings.astype(np.float32))
    
    def _check_guardrails(self, query: str) -> Tuple[bool, Optional[str]]:
        """Check if query violates guardrails."""
        query_lower = query.lower()
        
        for blocked in self.BLOCKED_TOPICS:
            if blocked in query_lower:
                return True, f"I cannot provide information about {blocked}. Please contact HR directly for sensitive matters."
        
        return False, None
    
    def _is_hr_related(self, query: str) -> bool:
        """Check if query is HR-related."""
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in self.HR_KEYWORDS)
    
    def answer(self, query: str, top_k: int = 3) -> FAQResponse:
        """
        Answer a user query using FAQ retrieval.
        
        Args:
            query: User's question
            top_k: Number of similar FAQs to consider
            
        Returns:
            FAQResponse with answer, confidence, and sources
        """
        # Check guardrails
        blocked, message = self._check_guardrails(query)
        if blocked:
            return FAQResponse(
                answer=message,
                confidence=1.0,
                sources=[],
                guardrail_triggered=True
            )
        
        # Check if HR-related
        if not self._is_hr_related(query):
            return FAQResponse(
                answer="I'm an HR assistant and can only help with HR-related questions such as leave policies, benefits, remote work, performance reviews, and company policies. How can I help you with these topics?",
                confidence=1.0,
                sources=[],
                guardrail_triggered=True
            )
        
        # Encode query
        query_embedding = self.embedding_model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        
        # Search similar FAQs
        scores, indices = self.index.search(query_embedding.astype(np.float32), top_k)
        
        # Get best match
        best_idx = indices[0][0]
        best_score = float(scores[0][0])
        best_faq = self.faqs[best_idx]
        
        # Determine confidence threshold
        if best_score >= 0.7:
            answer = best_faq['answer']
            confidence = best_score
        elif best_score >= 0.5:
            answer = f"{best_faq['answer']}\n\nNote: I'm not entirely sure this answers your question. Please rephrase if needed or contact HR for more specific information."
            confidence = best_score
        else:
            answer = "I couldn't find a specific answer to your question. Please try rephrasing or contact HR directly at hr@company.com for assistance."
            confidence = best_score
        
        # Collect sources
        sources = [self.faqs[idx]['topic'] for idx in indices[0] if idx < len(self.faqs)]
        
        return FAQResponse(
            answer=answer,
            confidence=confidence,
            sources=list(set(sources)),
            intent=best_faq.get('topic'),
            guardrail_triggered=False
        )
    
    def add_faq(self, topic: str, question: str, answer: str):
        """Add a new FAQ entry."""
        self.faqs.append({
            "topic": topic,
            "question": question,
            "answer": answer
        })
        self._build_index()
    
    def save_faqs(self, path: str):
        """Save FAQs to a JSON file."""
        with open(path, 'w') as f:
            json.dump({"faqs": self.faqs}, f, indent=2)


# Singleton instance
_faq_chatbot: Optional[FAQChatbot] = None


def get_faq_chatbot() -> FAQChatbot:
    """Get or create the FAQ chatbot singleton."""
    global _faq_chatbot
    if _faq_chatbot is None:
        _faq_chatbot = FAQChatbot()
    return _faq_chatbot
