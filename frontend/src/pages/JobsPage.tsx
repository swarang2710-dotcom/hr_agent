import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import { Input, Textarea } from '@/components/ui/Input'
import Badge from '@/components/ui/Badge'
import { jobsApi, Job, CreateJobRequest } from '@/lib/api'
import { formatDate, truncate } from '@/lib/utils'
import { Briefcase, Plus, X, Calendar, Users, ChevronRight } from 'lucide-react'
import toast from 'react-hot-toast'

export default function JobsPage() {
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [selectedJob, setSelectedJob] = useState<Job | null>(null)
  const queryClient = useQueryClient()

  const { data: jobs = [], isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: jobsApi.getAll,
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Briefcase className="w-7 h-7 text-primary-600" />
            Job Postings
          </h1>
          <p className="text-gray-500 mt-1">
            Manage job descriptions for candidate screening
          </p>
        </div>
        <Button onClick={() => setShowCreateModal(true)}>
          <Plus className="w-4 h-4" />
          Create Job
        </Button>
      </div>

      {/* Jobs Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <div className="skeleton h-6 w-3/4 mb-3" />
                <div className="skeleton h-4 w-1/2 mb-4" />
                <div className="skeleton h-20 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <Card>
          <CardContent className="p-12 text-center">
            <div className="w-16 h-16 rounded-full bg-gray-100 flex items-center justify-center mx-auto mb-4">
              <Briefcase className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No jobs yet</h3>
            <p className="text-gray-500 mb-4">
              Create your first job posting to start screening candidates
            </p>
            <Button onClick={() => setShowCreateModal(true)}>
              <Plus className="w-4 h-4" />
              Create Job
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {jobs.map((job) => (
            <Card key={job.id} hover onClick={() => setSelectedJob(job)}>
              <CardContent className="p-6">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="font-semibold text-gray-900">{job.title}</h3>
                    {job.department && (
                      <p className="text-sm text-gray-500">{job.department}</p>
                    )}
                  </div>
                  <Badge variant={job.status === 'active' ? 'success' : 'default'}>
                    {job.status}
                  </Badge>
                </div>

                {job.required_skills.length > 0 && (
                  <div className="flex flex-wrap gap-1 mb-4">
                    {job.required_skills.slice(0, 4).map((skill) => (
                      <Badge key={skill} size="sm">
                        {skill}
                      </Badge>
                    ))}
                    {job.required_skills.length > 4 && (
                      <Badge size="sm" variant="info">
                        +{job.required_skills.length - 4}
                      </Badge>
                    )}
                  </div>
                )}

                <div className="flex items-center justify-between text-sm text-gray-500">
                  <div className="flex items-center gap-1">
                    <Calendar className="w-4 h-4" />
                    {formatDate(job.created_at)}
                  </div>
                  <ChevronRight className="w-4 h-4" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Create Job Modal */}
      {showCreateModal && (
        <CreateJobModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={() => {
            setShowCreateModal(false)
            queryClient.invalidateQueries({ queryKey: ['jobs'] })
          }}
        />
      )}

      {/* Job Details Modal */}
      {selectedJob && (
        <JobDetailsModal job={selectedJob} onClose={() => setSelectedJob(null)} />
      )}
    </div>
  )
}

function CreateJobModal({
  onClose,
  onSuccess,
}: {
  onClose: () => void
  onSuccess: () => void
}) {
  const [title, setTitle] = useState('')
  const [department, setDepartment] = useState('')
  const [rawText, setRawText] = useState('')

  const createMutation = useMutation({
    mutationFn: (data: CreateJobRequest) => jobsApi.create(data),
    onSuccess: () => {
      toast.success('Job created successfully!')
      onSuccess()
    },
    onError: () => {
      toast.error('Failed to create job')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim() || !rawText.trim()) return

    createMutation.mutate({
      title: title.trim(),
      department: department.trim() || undefined,
      raw_text: rawText.trim(),
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Create Job Posting</CardTitle>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-md">
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="Job Title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Senior Software Engineer"
              required
            />

            <Input
              label="Department (Optional)"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="e.g., Engineering"
            />

            <Textarea
              label="Job Description"
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Paste the full job description here. Include required skills, experience, education, and responsibilities."
              rows={12}
              required
            />

            <div className="flex justify-end gap-3 pt-4">
              <Button type="button" variant="outline" onClick={onClose}>
                Cancel
              </Button>
              <Button type="submit" isLoading={createMutation.isPending}>
                Create Job
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}

function JobDetailsModal({ job, onClose }: { job: Job; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>{job.title}</CardTitle>
            {job.department && (
              <p className="text-sm text-gray-500 mt-1">{job.department}</p>
            )}
          </div>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-md">
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Required Skills */}
          {job.required_skills.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Required Skills</h4>
              <div className="flex flex-wrap gap-2">
                {job.required_skills.map((skill) => (
                  <Badge key={skill} variant="danger">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Preferred Skills */}
          {job.preferred_skills.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Preferred Skills</h4>
              <div className="flex flex-wrap gap-2">
                {job.preferred_skills.map((skill) => (
                  <Badge key={skill} variant="info">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Experience */}
          {(job.experience_min_years || job.experience_max_years) && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Experience</h4>
              <p className="text-gray-600">
                {job.experience_min_years && job.experience_max_years
                  ? `${job.experience_min_years} - ${job.experience_max_years} years`
                  : job.experience_min_years
                  ? `${job.experience_min_years}+ years`
                  : `Up to ${job.experience_max_years} years`}
              </p>
            </div>
          )}

          {/* Education */}
          {job.education_requirements.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Education</h4>
              <ul className="list-disc list-inside text-gray-600 space-y-1">
                {job.education_requirements.map((edu, i) => (
                  <li key={i}>{edu}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Responsibilities */}
          {job.responsibilities.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Responsibilities</h4>
              <ul className="list-disc list-inside text-gray-600 space-y-1">
                {job.responsibilities.map((resp, i) => (
                  <li key={i}>{resp}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button variant="outline" onClick={onClose}>
              Close
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
