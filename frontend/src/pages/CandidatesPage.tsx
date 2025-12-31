import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import Badge from '@/components/ui/Badge'
import { candidatesApi, Candidate } from '@/lib/api'
import { formatDate, getClassificationColor, getClassificationLabel, getStatusColor, formatPercentage } from '@/lib/utils'
import { Users, Search, Filter, ChevronRight } from 'lucide-react'
import { Input } from '@/components/ui/Input'
import { useState } from 'react'
import { cn } from '@/lib/utils'

export default function CandidatesPage() {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [classificationFilter, setClassificationFilter] = useState<string>('')

  const { data: candidates = [], isLoading } = useQuery({
    queryKey: ['candidates'],
    queryFn: () => candidatesApi.getAll(),
  })

  const filteredCandidates = candidates.filter((c) => {
    const matchesSearch = c.name.toLowerCase().includes(search.toLowerCase())
    const matchesStatus = !statusFilter || c.status === statusFilter
    const matchesClassification = !classificationFilter || c.classification === classificationFilter
    return matchesSearch && matchesStatus && matchesClassification
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Users className="w-7 h-7 text-primary-600" />
          Candidates
        </h1>
        <p className="text-gray-500 mt-1">
          View and manage all screened candidates
        </p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search candidates..."
                className="pl-10"
              />
            </div>
            <div className="flex gap-2">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
              >
                <option value="">All Status</option>
                <option value="pending">Pending</option>
                <option value="screening">Screening</option>
                <option value="selected">Selected</option>
                <option value="rejected">Rejected</option>
                <option value="interview_scheduled">Interview Scheduled</option>
              </select>
              <select
                value={classificationFilter}
                onChange={(e) => setClassificationFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
              >
                <option value="">All Classifications</option>
                <option value="good_fit">Good Fit</option>
                <option value="partial_fit">Partial Fit</option>
                <option value="bad_fit">Not a Fit</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Candidates List */}
      {isLoading ? (
        <Card>
          <CardContent className="p-6">
            <div className="space-y-4">
              {[1, 2, 3, 4, 5].map((i) => (
                <div key={i} className="flex items-center gap-4">
                  <div className="skeleton w-10 h-10 rounded-full" />
                  <div className="flex-1">
                    <div className="skeleton h-4 w-1/3 mb-2" />
                    <div className="skeleton h-3 w-1/4" />
                  </div>
                  <div className="skeleton h-6 w-20 rounded-full" />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      ) : filteredCandidates.length === 0 ? (
        <Card>
          <CardContent className="p-12 text-center">
            <div className="w-16 h-16 rounded-full bg-gray-100 flex items-center justify-center mx-auto mb-4">
              <Users className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No candidates found</h3>
            <p className="text-gray-500">
              {search || statusFilter || classificationFilter
                ? 'Try adjusting your filters'
                : 'Screen some resumes to see candidates here'}
            </p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <div className="divide-y divide-gray-100">
            {filteredCandidates.map((candidate) => (
              <CandidateRow key={candidate.id} candidate={candidate} />
            ))}
          </div>
        </Card>
      )}

      {/* Summary Stats */}
      {candidates.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-gray-900">{candidates.length}</p>
              <p className="text-sm text-gray-500">Total Candidates</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">
                {candidates.filter((c) => c.classification === 'good_fit').length}
              </p>
              <p className="text-sm text-gray-500">Good Fit</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-yellow-600">
                {candidates.filter((c) => c.classification === 'partial_fit').length}
              </p>
              <p className="text-sm text-gray-500">Partial Fit</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-red-600">
                {candidates.filter((c) => c.classification === 'bad_fit').length}
              </p>
              <p className="text-sm text-gray-500">Not a Fit</p>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}

function CandidateRow({ candidate }: { candidate: Candidate }) {
  return (
    <div className="flex items-center gap-4 p-4 hover:bg-gray-50 transition-colors cursor-pointer">
      {/* Avatar */}
      <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center flex-shrink-0">
        <span className="text-sm font-medium text-primary-700">
          {candidate.name
            .split(' ')
            .map((n) => n[0])
            .join('')
            .slice(0, 2)
            .toUpperCase()}
        </span>
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <h3 className="font-medium text-gray-900 truncate">{candidate.name}</h3>
        <p className="text-sm text-gray-500">{formatDate(candidate.created_at)}</p>
      </div>

      {/* Classification */}
      {candidate.classification && (
        <Badge
          variant={
            candidate.classification === 'good_fit'
              ? 'success'
              : candidate.classification === 'partial_fit'
              ? 'warning'
              : 'danger'
          }
        >
          {getClassificationLabel(candidate.classification)}
        </Badge>
      )}

      {/* Confidence Score */}
      {candidate.confidence_score && (
        <span className="text-sm font-medium text-gray-700">
          {formatPercentage(candidate.confidence_score)}
        </span>
      )}

      {/* Status */}
      <Badge className={getStatusColor(candidate.status)}>
        {candidate.status.replace('_', ' ')}
      </Badge>

      <ChevronRight className="w-5 h-5 text-gray-400" />
    </div>
  )
}
