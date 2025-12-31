import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import { Textarea } from '@/components/ui/Input'
import FileUpload from '@/components/FileUpload'
import ScreeningResultCard from '@/components/ScreeningResultCard'
import InterviewQuestionsCard from '@/components/InterviewQuestionsCard'
import { screeningApi, ScreeningResult } from '@/lib/api'
import { FileSearch, Sparkles, RotateCcw } from 'lucide-react'
import toast from 'react-hot-toast'

export default function ScreeningPage() {
  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [jobDescription, setJobDescription] = useState('')
  const [generateQuestions, setGenerateQuestions] = useState(true)
  const [result, setResult] = useState<ScreeningResult | null>(null)

  const screenMutation = useMutation({
    mutationFn: async () => {
      if (!resumeFile) throw new Error('Please upload a resume')
      if (!jobDescription.trim()) throw new Error('Please enter a job description')
      
      return screeningApi.screenWithFiles(resumeFile, jobDescription, generateQuestions)
    },
    onSuccess: (data) => {
      setResult(data)
      toast.success('Screening completed successfully!')
    },
    onError: (error: any) => {
      toast.error(error.message || 'Screening failed')
    },
  })

  const handleFilesSelected = (files: File[]) => {
    setResumeFile(files[0] || null)
  }

  const handleReset = () => {
    setResumeFile(null)
    setJobDescription('')
    setResult(null)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <FileSearch className="w-7 h-7 text-primary-600" />
            Resume Screening
          </h1>
          <p className="text-gray-500 mt-1">
            Upload a resume and job description to analyze candidate fit
          </p>
        </div>
        {result && (
          <Button variant="outline" onClick={handleReset}>
            <RotateCcw className="w-4 h-4" />
            New Screening
          </Button>
        )}
      </div>

      {!result ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Resume Upload */}
          <Card>
            <CardHeader>
              <CardTitle>Upload Resume</CardTitle>
            </CardHeader>
            <CardContent>
              <FileUpload
                onFilesSelected={handleFilesSelected}
                multiple={false}
                uploading={screenMutation.isPending}
              />
            </CardContent>
          </Card>

          {/* Job Description */}
          <Card>
            <CardHeader>
              <CardTitle>Job Description</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea
                placeholder="Paste the job description here...

Include:
- Job title and department
- Required skills and qualifications
- Years of experience needed
- Education requirements
- Key responsibilities"
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                rows={12}
                className="font-mono text-sm"
              />

              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={generateQuestions}
                  onChange={(e) => setGenerateQuestions(e.target.checked)}
                  className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                />
                <span className="text-sm text-gray-700">
                  Generate interview questions
                </span>
              </label>
            </CardContent>
          </Card>

          {/* Screen Button */}
          <div className="lg:col-span-2">
            <Button
              size="lg"
              className="w-full sm:w-auto"
              onClick={() => screenMutation.mutate()}
              isLoading={screenMutation.isPending}
              disabled={!resumeFile || !jobDescription.trim()}
            >
              <Sparkles className="w-5 h-5" />
              Analyze Candidate Fit
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Screening Result */}
          <ScreeningResultCard result={result} />

          {/* Interview Questions */}
          {result.interview_questions && (
            <InterviewQuestionsCard
              questions={result.interview_questions}
              candidateId={result.candidate_id}
            />
          )}

          {/* Feedback Section */}
          <Card>
            <CardHeader>
              <CardTitle>Rate this Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-500 mb-4">
                Your feedback helps us improve our screening accuracy
              </p>
              <div className="flex gap-3">
                <Button variant="outline" size="sm">
                  👍 Accurate
                </Button>
                <Button variant="outline" size="sm">
                  🤔 Partially Accurate
                </Button>
                <Button variant="outline" size="sm">
                  👎 Inaccurate
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
