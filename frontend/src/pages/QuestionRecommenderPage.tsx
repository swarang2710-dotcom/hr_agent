import React, { useState } from 'react';
import toast from 'react-hot-toast';
import { feedbackApi } from '@/lib/api';

interface GeneratedQuestion {
  question: string;
  category: string;
  difficulty: string;
  skill?: string;
}

interface QuestionResponse {
  log_id: number;  // For feedback reference
  questions: GeneratedQuestion[];
  job_title: string;
  skills: string[];
  model_used: string;
}

const QuestionRecommenderPage: React.FC = () => {
  const [jobTitle, setJobTitle] = useState('');
  const [skills, setSkills] = useState('');
  const [numQuestions, setNumQuestions] = useState(5);
  const [categories, setCategories] = useState<string[]>(['technical', 'behavioral']);
  const [isLoading, setIsLoading] = useState(false);
  const [questions, setQuestions] = useState<GeneratedQuestion[]>([]);
  const [savedQuestions, setSavedQuestions] = useState<GeneratedQuestion[]>([]);
  const [logId, setLogId] = useState<number | null>(null);  // Track log ID for feedback
  const [feedbackGiven, setFeedbackGiven] = useState<Set<string>>(new Set());  // Track which questions got feedback

  const availableCategories = [
    { id: 'technical', label: 'Technical', color: 'blue' },
    { id: 'behavioral', label: 'Behavioral', color: 'green' },
    { id: 'scenario', label: 'Scenario', color: 'purple' }
  ];

  const handleCategoryToggle = (category: string) => {
    setCategories(prev => 
      prev.includes(category)
        ? prev.filter(c => c !== category)
        : [...prev, category]
    );
  };

  const handleGenerate = async () => {
    if (!jobTitle.trim()) return;

    setIsLoading(true);
    try {
      const response = await fetch('/api/questions/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_title: jobTitle,
          skills: skills.split(',').map(s => s.trim()).filter(Boolean),
          num_questions: numQuestions,
          categories: categories
        })
      });

      if (response.ok) {
        const data: QuestionResponse = await response.json();
        setQuestions(data.questions);
        setLogId(data.log_id);  // Store log ID for feedback
        setFeedbackGiven(new Set());  // Reset feedback tracking
      } else {
        // Demo fallback
        const demoQuestions: GeneratedQuestion[] = [
          {
            question: `Explain your experience with the core technologies required for this ${jobTitle} role.`,
            category: 'technical',
            difficulty: 'medium',
            skill: skills.split(',')[0]?.trim() || 'general'
          },
          {
            question: 'Tell me about a challenging project you worked on and how you overcame obstacles.',
            category: 'behavioral',
            difficulty: 'medium'
          },
          {
            question: `How would you approach debugging a production issue in a ${jobTitle} context?`,
            category: 'scenario',
            difficulty: 'hard'
          },
          {
            question: 'Describe your approach to code reviews and ensuring code quality.',
            category: 'behavioral',
            difficulty: 'easy'
          },
          {
            question: `What best practices do you follow when working with ${skills.split(',')[0]?.trim() || 'your primary technology'}?`,
            category: 'technical',
            difficulty: 'medium'
          }
        ];
        setQuestions(demoQuestions.slice(0, numQuestions));
      }
    } catch (error) {
      console.error('Error generating questions:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveQuestion = (question: GeneratedQuestion) => {
    if (!savedQuestions.find(q => q.question === question.question)) {
      setSavedQuestions(prev => [...prev, question]);
    }
  };

  const handleRemoveSaved = (question: GeneratedQuestion) => {
    setSavedQuestions(prev => prev.filter(q => q.question !== question.question));
  };

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty) {
      case 'easy': return 'text-green-600 bg-green-100';
      case 'medium': return 'text-yellow-600 bg-yellow-100';
      case 'hard': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  const getCategoryColor = (category: string) => {
    switch (category) {
      case 'technical': return 'text-blue-600 bg-blue-100';
      case 'behavioral': return 'text-green-600 bg-green-100';
      case 'scenario': return 'text-purple-600 bg-purple-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  return (
    <div className="p-6 bg-gray-50 min-h-full">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Interview Question Generator</h1>
        <p className="text-gray-600 mt-1">
          AI-powered question generation using fine-tuned T5 model
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Input Panel */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Configuration</h2>
            
            {/* Job Title */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Job Title *
              </label>
              <input
                type="text"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="e.g., Senior Software Engineer"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              />
            </div>

            {/* Skills */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Skills (comma-separated)
              </label>
              <input
                type="text"
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
                placeholder="e.g., Python, React, AWS"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              />
            </div>

            {/* Number of Questions */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Number of Questions: {numQuestions}
              </label>
              <input
                type="range"
                min="1"
                max="15"
                value={numQuestions}
                onChange={(e) => setNumQuestions(parseInt(e.target.value))}
                className="w-full"
              />
            </div>

            {/* Categories */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Question Categories
              </label>
              <div className="space-y-2">
                {availableCategories.map((cat) => (
                  <label
                    key={cat.id}
                    className="flex items-center space-x-2 cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={categories.includes(cat.id)}
                      onChange={() => handleCategoryToggle(cat.id)}
                      className="rounded text-indigo-600 focus:ring-indigo-500"
                    />
                    <span className="text-sm text-gray-700">{cat.label}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Generate Button */}
            <button
              onClick={handleGenerate}
              disabled={!jobTitle.trim() || isLoading || categories.length === 0}
              className="w-full py-3 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
            >
              {isLoading ? (
                <>
                  <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span>Generating...</span>
                </>
              ) : (
                <>
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  <span>Generate Questions</span>
                </>
              )}
            </button>

            {/* Model Info */}
            <div className="mt-4 p-3 bg-gray-50 rounded-lg">
              <div className="flex items-center space-x-2 text-sm text-gray-600">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>Using: FLAN-T5 Fine-tuned</span>
              </div>
            </div>
          </div>
        </div>

        {/* Generated Questions */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">
                Generated Questions
              </h2>
              {questions.length > 0 && (
                <span className="text-sm text-gray-500">
                  {questions.length} question(s)
                </span>
              )}
            </div>

            {questions.length === 0 ? (
              <div className="text-center py-12 text-gray-500">
                <svg className="w-16 h-16 mx-auto mb-4 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <p>Enter job details and click Generate</p>
                <p className="text-sm">to create interview questions</p>
              </div>
            ) : (
              <div className="space-y-4">
                {questions.map((q, index) => (
                  <div
                    key={index}
                    className="p-4 border border-gray-200 rounded-lg hover:border-indigo-300 transition-colors"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="text-gray-900 font-medium mb-2">
                          {index + 1}. {q.question}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          <span className={`px-2 py-1 text-xs font-medium rounded-full ${getCategoryColor(q.category)}`}>
                            {q.category}
                          </span>
                          <span className={`px-2 py-1 text-xs font-medium rounded-full ${getDifficultyColor(q.difficulty)}`}>
                            {q.difficulty}
                          </span>
                          {q.skill && (
                            <span className="px-2 py-1 text-xs font-medium rounded-full text-gray-600 bg-gray-100">
                              {q.skill}
                            </span>
                          )}
                        </div>
                      </div>
                      
                      {/* Thumbs Up/Down Feedback */}
                      <div className="flex items-center gap-1 ml-2">
                        {!feedbackGiven.has(q.question) ? (
                          <>
                            <button
                              onClick={async () => {
                                try {
                                  await feedbackApi.submitQuestionThumbs({
                                    log_id: logId ?? undefined,
                                    query: `${jobTitle} - ${skills}`,
                                    response: q.question,
                                    thumbs_up: true,
                                  });
                                  setFeedbackGiven(prev => new Set([...prev, q.question]));
                                  toast.success('👍 Thanks!');
                                } catch {
                                  toast.error('Failed to submit feedback');
                                }
                              }}
                              className="p-1.5 rounded hover:bg-green-100 text-gray-400 hover:text-green-600 transition-colors"
                              title="Good question"
                            >
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5" />
                              </svg>
                            </button>
                            <button
                              onClick={async () => {
                                try {
                                  await feedbackApi.submitQuestionThumbs({
                                    log_id: logId ?? undefined,
                                    query: `${jobTitle} - ${skills}`,
                                    response: q.question,
                                    thumbs_up: false,
                                  });
                                  setFeedbackGiven(prev => new Set([...prev, q.question]));
                                  toast.success('👎 Thanks for feedback!');
                                } catch {
                                  toast.error('Failed to submit feedback');
                                }
                              }}
                              className="p-1.5 rounded hover:bg-red-100 text-gray-400 hover:text-red-600 transition-colors"
                              title="Not helpful"
                            >
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018a2 2 0 01.485.06l3.76.94m-7 10v5a2 2 0 002 2h.096c.5 0 .905-.405.905-.904 0-.715.211-1.413.608-2.008L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5" />
                              </svg>
                            </button>
                          </>
                        ) : (
                          <span className="text-xs text-green-600 px-2">✓ Feedback sent</span>
                        )}
                      </div>
                      
                      <button
                        onClick={() => handleSaveQuestion(q)}
                        className={`ml-2 p-2 rounded-lg transition-colors ${
                          savedQuestions.find(s => s.question === q.question)
                            ? 'bg-yellow-100 text-yellow-600'
                            : 'hover:bg-gray-100 text-gray-400 hover:text-gray-600'
                        }`}
                        title="Save question"
                      >
                        <svg className="w-5 h-5" fill={savedQuestions.find(s => s.question === q.question) ? 'currentColor' : 'none'} stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
                        </svg>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Saved Questions */}
          {savedQuestions.length > 0 && (
            <div className="bg-white rounded-xl shadow-sm p-6 mt-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-gray-900">
                  Saved Questions
                </h2>
                <span className="px-2 py-1 bg-yellow-100 text-yellow-700 text-sm rounded-full">
                  {savedQuestions.length} saved
                </span>
              </div>

              <div className="space-y-3">
                {savedQuestions.map((q, index) => (
                  <div
                    key={index}
                    className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg flex items-start justify-between"
                  >
                    <div className="flex-1">
                      <p className="text-gray-900 text-sm">{q.question}</p>
                      <div className="flex gap-2 mt-2">
                        <span className={`px-2 py-0.5 text-xs rounded-full ${getCategoryColor(q.category)}`}>
                          {q.category}
                        </span>
                      </div>
                    </div>
                    <button
                      onClick={() => handleRemoveSaved(q)}
                      className="ml-2 p-1 text-red-500 hover:bg-red-100 rounded transition-colors"
                      title="Remove"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  </div>
                ))}
              </div>

              {/* Export Button */}
              <button
                onClick={() => {
                  const text = savedQuestions.map((q, i) => 
                    `${i + 1}. [${q.category}] ${q.question}`
                  ).join('\n');
                  navigator.clipboard.writeText(text);
                }}
                className="mt-4 w-full py-2 border border-indigo-600 text-indigo-600 rounded-lg hover:bg-indigo-50 transition-colors flex items-center justify-center space-x-2"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3" />
                </svg>
                <span>Copy to Clipboard</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default QuestionRecommenderPage;
