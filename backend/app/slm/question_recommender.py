"""
T5-based Question Recommender Model

Fine-tuned T5 model specifically for generating interview questions.
Separate from the Policy chatbot to avoid checkpoint mixing.

IMPORTANT: Uses checkpoints/question_gen_finetuned/ (NOT flan_finetuned!)
LATEST CHECKPOINT: checkpoint-2110 (retrained Dec 31, 2025)
"""
import os
import torch
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from transformers import T5ForConditionalGeneration, T5Tokenizer

# Model paths - SEPARATE from Policy chatbot model
# Policy chatbot uses: checkpoints/flan_finetuned/
# Question recommender uses: checkpoints/question_gen_finetuned/
QUESTION_MODEL_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "checkpoints",
    "question_gen_finetuned"  # DIFFERENT from flan_finetuned!
)

# EXPLICITLY use the latest retrained checkpoint
LATEST_CHECKPOINT = "checkpoint-2110"

# Base model if no fine-tuned checkpoint exists
BASE_MODEL = "google/flan-t5-small"


def get_device():
    """Get the best available device for inference."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


@dataclass
class GeneratedQuestion:
    """A generated interview question."""
    question: str
    category: str  # technical, behavioral, scenario
    focus_area: str
    difficulty: str
    confidence: float


class QuestionRecommender:
    """
    T5-based model for generating interview questions.
    
    Uses a separate checkpoint from the FAQ chatbot to avoid weight conflicts.
    Fine-tuned on interview question generation task.
    """
    
    # Question templates for fallback
    TECHNICAL_TEMPLATES = [
        "Explain how {skill} works and when you would use it.",
        "What are the key differences between {skill} and its alternatives?",
        "Describe a challenging problem you solved using {skill}.",
        "How would you optimize {skill} implementation for performance?",
        "What best practices do you follow when working with {skill}?"
    ]
    
    BEHAVIORAL_TEMPLATES = [
        "Tell me about a time when you had to learn a new technology quickly.",
        "Describe a situation where you had to work with a difficult team member.",
        "How do you handle tight deadlines and competing priorities?",
        "Give an example of when you took initiative on a project.",
        "Tell me about a mistake you made and what you learned from it."
    ]
    
    SCENARIO_TEMPLATES = [
        "If you discovered a critical bug in production, what steps would you take?",
        "How would you approach designing a system for {skill}?",
        "If your team disagreed on a technical approach, how would you resolve it?",
        "How would you handle a situation where requirements changed mid-project?",
        "What would you do if you realized a deadline was unrealistic?"
    ]
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize the question recommender.
        
        Args:
            model_path: Path to fine-tuned model. If None, uses latest checkpoint.
        """
        self.device = get_device()
        print(f"🎯 Initializing Question Recommender on {self.device}...")
        
        # Determine model path - PREFER the latest checkpoint
        if model_path and os.path.exists(model_path):
            load_path = model_path
        elif os.path.exists(os.path.join(QUESTION_MODEL_DIR, LATEST_CHECKPOINT)):
            # Use the explicitly defined latest checkpoint
            load_path = os.path.join(QUESTION_MODEL_DIR, LATEST_CHECKPOINT)
        elif os.path.exists(os.path.join(QUESTION_MODEL_DIR, "final")):
            load_path = os.path.join(QUESTION_MODEL_DIR, "final")
        elif os.path.exists(QUESTION_MODEL_DIR):
            # Find latest checkpoint by number
            checkpoints = [d for d in os.listdir(QUESTION_MODEL_DIR) if d.startswith("checkpoint-")]
            if checkpoints:
                latest = sorted(checkpoints, key=lambda x: int(x.split("-")[1]))[-1]
                load_path = os.path.join(QUESTION_MODEL_DIR, latest)
            else:
                load_path = BASE_MODEL
        else:
            load_path = BASE_MODEL
        
        print(f"📂 Loading Question Recommender from: {load_path}")
        
        # Load model and tokenizer
        self.tokenizer = T5Tokenizer.from_pretrained(
            load_path if load_path != BASE_MODEL else BASE_MODEL
        )
        self.model = T5ForConditionalGeneration.from_pretrained(load_path)
        self.model.to(self.device)
        self.model.eval()
        
        self.load_path = load_path
        self.is_fine_tuned = load_path != BASE_MODEL
        print(f"✅ Question Recommender ready (fine-tuned: {self.is_fine_tuned}, checkpoint: {os.path.basename(load_path)})")
    
    def generate_questions(
        self,
        skills: List[str],
        job_title: str,
        experience_years: float = 3.0,
        num_questions: int = 3,
        categories: Optional[List[str]] = None
    ) -> List[GeneratedQuestion]:
        """
        Generate interview questions based on candidate profile.
        
        Args:
            skills: List of candidate skills
            job_title: Target job title
            experience_years: Years of experience
            num_questions: Number of questions per category
            categories: Question categories to generate (default: all)
            
        Returns:
            List of GeneratedQuestion objects
        """
        if categories is None:
            categories = ["technical", "behavioral", "scenario"]
        
        questions = []
        
        for category in categories:
            if category == "technical":
                questions.extend(
                    self._generate_technical_questions(skills, job_title, num_questions)
                )
            elif category == "behavioral":
                questions.extend(
                    self._generate_behavioral_questions(job_title, experience_years, num_questions)
                )
            elif category == "scenario":
                questions.extend(
                    self._generate_scenario_questions(skills, job_title, num_questions)
                )
        
        return questions
    
    def _generate_technical_questions(
        self,
        skills: List[str],
        job_title: str,
        num_questions: int
    ) -> List[GeneratedQuestion]:
        """Generate technical interview questions focused on candidate's KEY SKILLS."""
        questions = []
        
        # Prioritize skills - generate questions for each key skill
        for i, skill in enumerate(skills[:num_questions]):
            # Create skill-focused prompt that asks about the SPECIFIC skill
            prompt = f"""Generate a detailed technical interview question for a {job_title} candidate.
The question MUST assess their knowledge and experience with {skill}.
Focus on practical application, best practices, or problem-solving with {skill}.
Question:"""
            
            # Generate with T5
            generated = self._generate_with_model(prompt, max_length=120)
            
            # Clean up the generated text
            generated = self._clean_generated_question(generated, skill)
            
            # If model generation is poor, use skill-specific template
            if not generated or len(generated) < 20 or skill.lower() not in generated.lower():
                template = self.TECHNICAL_TEMPLATES[i % len(self.TECHNICAL_TEMPLATES)]
                generated = template.format(skill=skill)
            
            # Determine difficulty based on skill complexity
            difficulty = self._estimate_difficulty(skill)
            
            questions.append(GeneratedQuestion(
                question=generated,
                category="technical",
                focus_area=skill,
                difficulty=difficulty,
                confidence=0.9 if self.is_fine_tuned else 0.7
            ))
        
        return questions
    
    def _clean_generated_question(self, text: str, skill: str) -> str:
        """Clean up generated question and ensure it's skill-relevant."""
        if not text:
            return ""
        
        # Remove common prefixes
        prefixes = ["Question:", "Q:", "Here's a question:", "Interview question:"]
        for prefix in prefixes:
            if text.lower().startswith(prefix.lower()):
                text = text[len(prefix):].strip()
        
        # Ensure it ends with a question mark
        text = text.strip()
        if text and not text.endswith("?"):
            text += "?"
        
        return text
    
    def _generate_behavioral_questions(
        self,
        job_title: str,
        experience_years: float,
        num_questions: int
    ) -> List[GeneratedQuestion]:
        """Generate behavioral interview questions."""
        questions = []
        
        # Behavioral questions based on experience level
        if experience_years < 2:
            focus_areas = ["learning ability", "teamwork", "adaptability"]
        elif experience_years < 5:
            focus_areas = ["problem solving", "initiative", "collaboration"]
        else:
            focus_areas = ["leadership", "mentoring", "strategic thinking"]
        
        for i in range(min(num_questions, len(focus_areas))):
            focus = focus_areas[i]
            prompt = f"Generate a behavioral interview question for a {job_title} about {focus}:"
            
            generated = self._generate_with_model(prompt)
            
            if not generated or len(generated) < 20:
                generated = self.BEHAVIORAL_TEMPLATES[i % len(self.BEHAVIORAL_TEMPLATES)]
            
            questions.append(GeneratedQuestion(
                question=generated,
                category="behavioral",
                focus_area=focus,
                difficulty="medium",
                confidence=0.8 if self.is_fine_tuned else 0.65
            ))
        
        return questions
    
    def _generate_scenario_questions(
        self,
        skills: List[str],
        job_title: str,
        num_questions: int
    ) -> List[GeneratedQuestion]:
        """Generate scenario-based interview questions incorporating candidate's skills."""
        questions = []
        
        scenarios = ["debugging a production issue", "designing a new system", "handling technical disagreement", "meeting a tight deadline"]
        
        for i in range(num_questions):
            scenario = scenarios[i % len(scenarios)]
            # Use the candidate's actual skill in the scenario
            skill = skills[i % len(skills)] if skills else "the technology stack"
            
            prompt = f"""Generate a scenario-based interview question for a {job_title}.
The scenario should involve {scenario} using {skill}.
The question should test problem-solving and practical experience with {skill}.
Question:"""
            
            generated = self._generate_with_model(prompt, max_length=150)
            generated = self._clean_generated_question(generated, skill)
            
            if not generated or len(generated) < 20:
                template = self.SCENARIO_TEMPLATES[i % len(self.SCENARIO_TEMPLATES)]
                generated = template.format(skill=skill)
            
            questions.append(GeneratedQuestion(
                question=generated,
                category="scenario",
                focus_area=f"{scenario} with {skill}",
                difficulty="hard",
                confidence=0.85 if self.is_fine_tuned else 0.6
            ))
        
        return questions
    
    def _generate_with_model(self, prompt: str, max_length: int = 100) -> str:
        """Generate text using the T5 model."""
        try:
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                max_length=256,
                truncation=True
            ).to(self.device)
            
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=max_length,
                    num_beams=4,
                    early_stopping=True,
                    no_repeat_ngram_size=2,
                    temperature=0.7,
                    do_sample=True,
                    top_p=0.9
                )
            
            generated = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return generated.strip()
        
        except Exception as e:
            print(f"⚠️ Generation error: {e}")
            return ""
    
    def _estimate_difficulty(self, skill: str) -> str:
        """Estimate question difficulty based on skill."""
        advanced_skills = [
            "kubernetes", "distributed systems", "machine learning", "system design",
            "microservices", "cloud architecture", "security", "optimization"
        ]
        basic_skills = [
            "html", "css", "git", "sql basics", "python basics", "javascript basics"
        ]
        
        skill_lower = skill.lower()
        
        if any(adv in skill_lower for adv in advanced_skills):
            return "hard"
        elif any(basic in skill_lower for basic in basic_skills):
            return "easy"
        return "medium"
    
    def save_checkpoint(self, path: str):
        """Save model checkpoint."""
        os.makedirs(path, exist_ok=True)
        self.model.save_pretrained(path)
        self.tokenizer.save_pretrained(path)
        print(f"💾 Checkpoint saved to {path}")


# Singleton instance
_question_recommender: Optional[QuestionRecommender] = None


def get_question_recommender() -> QuestionRecommender:
    """Get or create the question recommender singleton."""
    global _question_recommender
    if _question_recommender is None:
        _question_recommender = QuestionRecommender()
    return _question_recommender
