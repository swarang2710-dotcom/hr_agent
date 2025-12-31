import { ScreeningResult } from '@/lib/api'
import { cn, getClassificationColor, getClassificationLabel, formatPercentage } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from './ui/Card'
import Badge from './ui/Badge'
import {
  CheckCircle,
  XCircle,
  AlertCircle,
  TrendingUp,
  TrendingDown,
  Award,
  Briefcase,
  GraduationCap,
  Star,
} from 'lucide-react'

interface ScreeningResultCardProps {
  result: ScreeningResult
  className?: string
}

export default function ScreeningResultCard({ result, className }: ScreeningResultCardProps) {
  const classificationIcon = {
    good_fit: <CheckCircle className="w-5 h-5" />,
    partial_fit: <AlertCircle className="w-5 h-5" />,
    bad_fit: <XCircle className="w-5 h-5" />,
  }

  const scoreConfig = [
    { key: 'skill_score', label: 'Skills', icon: Star, weight: 35 },
    { key: 'experience_score', label: 'Experience', icon: Briefcase, weight: 25 },
    { key: 'education_score', label: 'Education', icon: GraduationCap, weight: 20 },
    { key: 'certification_score', label: 'Certifications', icon: Award, weight: 20 },
  ]

  return (
    <Card className={cn('overflow-hidden', className)}>
      {/* Header with classification */}
      <div
        className={cn(
          'px-6 py-4 border-b',
          result.classification === 'good_fit' && 'bg-green-50 border-green-100',
          result.classification === 'partial_fit' && 'bg-yellow-50 border-yellow-100',
          result.classification === 'bad_fit' && 'bg-red-50 border-red-100'
        )}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div
              className={cn(
                'w-10 h-10 rounded-full flex items-center justify-center',
                result.classification === 'good_fit' && 'bg-green-100 text-green-600',
                result.classification === 'partial_fit' && 'bg-yellow-100 text-yellow-600',
                result.classification === 'bad_fit' && 'bg-red-100 text-red-600'
              )}
            >
              {classificationIcon[result.classification]}
            </div>
            <div>
              <h3 className="text-lg font-semibold text-gray-900">{result.name}</h3>
              <p
                className={cn(
                  'text-sm font-medium',
                  result.classification === 'good_fit' && 'text-green-700',
                  result.classification === 'partial_fit' && 'text-yellow-700',
                  result.classification === 'bad_fit' && 'text-red-700'
                )}
              >
                {getClassificationLabel(result.classification)}
              </p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-2xl font-bold text-gray-900">
              {formatPercentage(result.confidence_score)}
            </p>
            <p className="text-xs text-gray-500">Confidence</p>
          </div>
        </div>
      </div>

      <CardContent className="space-y-6">
        {/* Score Breakdown */}
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-3">Score Breakdown</h4>
          <div className="space-y-3">
            {scoreConfig.map(({ key, label, icon: Icon, weight }) => {
              const score = result.scoring_breakdown[key as keyof typeof result.scoring_breakdown] || 0
              return (
                <div key={key} className="flex items-center gap-3">
                  <Icon className="w-4 h-4 text-gray-400" />
                  <div className="flex-1">
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-sm text-gray-600">{label}</span>
                      <span className="text-sm font-medium text-gray-900">
                        {formatPercentage(score)}
                      </span>
                    </div>
                    <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className={cn(
                          'h-full rounded-full transition-all',
                          score >= 0.7 && 'bg-green-500',
                          score >= 0.4 && score < 0.7 && 'bg-yellow-500',
                          score < 0.4 && 'bg-red-500'
                        )}
                        style={{ width: `${score * 100}%` }}
                      />
                    </div>
                  </div>
                  <span className="text-xs text-gray-400 w-8">{weight}%</span>
                </div>
              )
            })}
          </div>
        </div>

        {/* Skills Match */}
        <div className="grid grid-cols-2 gap-4">
          {/* Matched Skills */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <TrendingUp className="w-4 h-4 text-green-500" />
              <h4 className="text-sm font-medium text-gray-700">Matched Skills</h4>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {result.matching_result.matched_skills.slice(0, 8).map((skill) => (
                <Badge key={skill} variant="success" size="sm">
                  {skill}
                </Badge>
              ))}
              {result.matching_result.matched_skills.length > 8 && (
                <Badge variant="default" size="sm">
                  +{result.matching_result.matched_skills.length - 8} more
                </Badge>
              )}
            </div>
          </div>

          {/* Missing Skills */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <TrendingDown className="w-4 h-4 text-red-500" />
              <h4 className="text-sm font-medium text-gray-700">Missing Skills</h4>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {result.matching_result.missing_skills.slice(0, 8).map((skill) => (
                <Badge key={skill} variant="danger" size="sm">
                  {skill}
                </Badge>
              ))}
              {result.matching_result.missing_skills.length > 8 && (
                <Badge variant="default" size="sm">
                  +{result.matching_result.missing_skills.length - 8} more
                </Badge>
              )}
            </div>
          </div>
        </div>

        {/* Strengths & Weaknesses */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <h4 className="text-sm font-medium text-green-700 mb-2">Strengths</h4>
            <ul className="space-y-1">
              {result.strengths.slice(0, 4).map((strength, i) => (
                <li key={i} className="text-sm text-gray-600 flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                  {strength}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4 className="text-sm font-medium text-red-700 mb-2">Areas of Concern</h4>
            <ul className="space-y-1">
              {result.weaknesses.slice(0, 4).map((weakness, i) => (
                <li key={i} className="text-sm text-gray-600 flex items-start gap-2">
                  <XCircle className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" />
                  {weakness}
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Recommendation */}
        <div className="p-4 bg-gray-50 rounded-lg">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Recommendation</h4>
          <p className="text-sm text-gray-600">{result.recommendation}</p>
        </div>
      </CardContent>
    </Card>
  )
}
