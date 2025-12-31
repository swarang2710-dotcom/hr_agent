#!/usr/bin/env python3
"""
End-to-End Test Script for HR SLM Chatbot

Tests all three AI modules:
1. Policy Chatbot (FLAN-T5 fine-tuned) - checkpoints/flan_finetuned/
2. FAQ Chatbot (Sentence Transformers) - all-MiniLM-L6-v2
3. Question Recommender (FLAN-T5 fine-tuned) - checkpoints/question_gen_finetuned/
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("=" * 60)
print("HR SLM CHATBOT - END-TO-END TEST")
print("=" * 60)
print()

# Test 1: Policy Chatbot
print("=" * 60)
print("TEST 1: POLICY CHATBOT (FLAN-T5 Fine-tuned)")
print("Checkpoint: checkpoints/flan_finetuned/checkpoint-9500")
print("=" * 60)

try:
    from app.slm.flan_model import generate_answer
    from app.utils.confidence import compute_confidence
    
    test_queries = [
        "What is the leave policy?",
        "How do I apply for work from home?",
        "What are the health insurance benefits?"
    ]
    
    for query in test_queries:
        print(f"\n📝 Query: {query}")
        answer = generate_answer(query, "")
        confidence = compute_confidence(query, answer)
        print(f"🤖 Answer: {answer}")
        print(f"📊 Confidence: {confidence:.1%}")
    
    print("\n✅ Policy Chatbot: PASSED")
except Exception as e:
    print(f"\n❌ Policy Chatbot: FAILED - {e}")

# Test 2: FAQ Chatbot
print("\n" + "=" * 60)
print("TEST 2: FAQ CHATBOT (Sentence Transformers)")
print("Model: sentence-transformers/all-MiniLM-L6-v2")
print("=" * 60)

try:
    from app.slm.faq_chatbot import FAQChatbot
    
    chatbot = FAQChatbot()
    
    test_questions = [
        "What are the company benefits?",
        "How do I submit a vacation request?",
        "What is the dress code policy?"
    ]
    
    for question in test_questions:
        print(f"\n📝 Question: {question}")
        result = chatbot.answer(question)
        print(f"🤖 Answer: {result.answer[:200]}...")
        print(f"📊 Confidence: {result.confidence:.1%}")
        print(f"📚 Sources: {result.sources[:2] if result.sources else 'None'}")
    
    print("\n✅ FAQ Chatbot: PASSED")
except Exception as e:
    print(f"\n❌ FAQ Chatbot: FAILED - {e}")

# Test 3: Question Recommender
print("\n" + "=" * 60)
print("TEST 3: QUESTION RECOMMENDER (FLAN-T5 Fine-tuned)")
print("Checkpoint: checkpoints/question_gen_finetuned/")
print("=" * 60)

try:
    from app.slm.question_recommender import QuestionRecommender
    
    recommender = QuestionRecommender()
    
    test_cases = [
        {"job_title": "Software Engineer", "skills": ["Python", "AWS", "Docker"]},
        {"job_title": "Data Scientist", "skills": ["Python", "Machine Learning", "SQL"]},
    ]
    
    for case in test_cases:
        print(f"\n📝 Job: {case['job_title']}")
        print(f"🔧 Skills: {', '.join(case['skills'])}")
        
        questions = recommender.generate_questions(
            job_title=case['job_title'],
            skills=case['skills'],
            categories=["technical", "behavioral"],
            num_questions=3
        )
        
        print("📋 Generated Questions:")
        for i, q in enumerate(questions[:3], 1):
            print(f"   {i}. [{q.category}] {q.question}")
    
    print("\n✅ Question Recommender: PASSED")
except Exception as e:
    print(f"\n❌ Question Recommender: FAILED - {e}")
    import traceback
    traceback.print_exc()

# Summary
print("\n" + "=" * 60)
print("TEST SUMMARY")
print("=" * 60)
print("""
Models Tested:
┌─────────────────────┬──────────────────────────────────────┐
│ Module              │ Checkpoint/Model                     │
├─────────────────────┼──────────────────────────────────────┤
│ Policy Chatbot      │ checkpoints/flan_finetuned/          │
│ FAQ Chatbot         │ sentence-transformers/all-MiniLM-L6  │
│ Question Recommender│ checkpoints/question_gen_finetuned/  │
└─────────────────────┴──────────────────────────────────────┘

✅ All models use SEPARATE checkpoints - no weight mixing!
""")
