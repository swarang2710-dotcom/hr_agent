import { InterviewQuestions, Question } from '@/lib/api'
import { Card, CardContent, CardHeader, CardTitle } from './ui/Card'
import Badge from './ui/Badge'
import StarRating from './StarRating'
import { MessageSquare, Lightbulb, Users, ThumbsUp, ThumbsDown } from 'lucide-react'
import { useState } from 'react'
import { feedbackApi } from '@/lib/api'
import toast from 'react-hot-toast'

interface InterviewQuestionsCardProps {
  questions: InterviewQuestions
  candidateId?: string
  className?: string
}

export default function InterviewQuestionsCard({
  questions,
  candidateId,
  className,
}: InterviewQuestionsCardProps) {
  const [ratings, setRatings] = useState<Record<string, number>>({})

  const handleRateQuestion = async (question: string, rating: number, type: string) => {
    setRatings((prev) => ({ ...prev, [question]: rating }))
    
    try {
      await feedbackApi.submitQuestionFeedback({
        candidate_id: candidateId,
        rating,
        feedback_type: type,
        query: question,
        answer: '',
      })
      toast.success('Thank you for your feedback!')
    } catch {
      toast.error('Failed to submit feedback')
    }
  }

  const QuestionSection = ({
    title,
    icon: Icon,
    questions,
    type,
    variant,
  }: {
    title: string
    icon: any
    questions: Question[]
    type: string
    variant: 'info' | 'warning' | 'success'
  }) => (
    <div>
      <div className="flex items-center gap-2 mb-4">
        <Icon className="w-5 h-5 text-gray-500" />
        <h4 className="font-medium text-gray-900">{title}</h4>
        <Badge variant={variant}>{questions.length}</Badge>
      </div>
      <div className="space-y-4">
        {questions.map((q, i) => (
          <div
            key={i}
            className="p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
          >
            <p className="text-sm text-gray-800 font-medium mb-2">{q.question}</p>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Badge variant="default" size="sm">
                  {q.focus_area}
                </Badge>
                {q.difficulty && (
                  <Badge
                    variant={
                      q.difficulty === 'hard'
                        ? 'danger'
                        : q.difficulty === 'medium'
                        ? 'warning'
                        : 'success'
                    }
                    size="sm"
                  >
                    {q.difficulty}
                  </Badge>
                )}
              </div>
              <div className="flex items-center gap-3">
                <StarRating
                  rating={ratings[q.question] || 0}
                  onChange={(r) => handleRateQuestion(q.question, r, type)}
                  size="sm"
                />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <MessageSquare className="w-5 h-5 text-primary-600" />
          Suggested Interview Questions
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-8">
        {questions.technical.length > 0 && (
          <QuestionSection
            title="Technical Questions"
            icon={Lightbulb}
            questions={questions.technical}
            type="technical"
            variant="info"
          />
        )}
        
        {questions.scenario.length > 0 && (
          <QuestionSection
            title="Scenario-Based Questions"
            icon={MessageSquare}
            questions={questions.scenario}
            type="scenario"
            variant="warning"
          />
        )}
        
        {questions.behavioral.length > 0 && (
          <QuestionSection
            title="Behavioral Questions"
            icon={Users}
            questions={questions.behavioral}
            type="behavioral"
            variant="success"
          />
        )}
      </CardContent>
    </Card>
  )
}
