import { Link } from 'react-router-dom'
import { Card, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import {
  Users,
  Briefcase,
  FileSearch,
  MessageCircle,
  TrendingUp,
  CheckCircle,
  AlertCircle,
  XCircle,
  ArrowRight,
} from 'lucide-react'

export default function Dashboard() {
  // In production, these would come from the API
  const stats = {
    totalCandidates: 127,
    activeJobs: 8,
    pendingScreenings: 23,
    chatSessions: 45,
  }

  const recentActivity = [
    { type: 'screening', message: 'John Doe screened for Senior Developer', time: '5 min ago' },
    { type: 'job', message: 'New job posting: Product Manager', time: '1 hour ago' },
    { type: 'chat', message: '3 new chatbot conversations', time: '2 hours ago' },
  ]

  const classificationData = [
    { label: 'Good Fit', count: 45, percentage: 35, icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50' },
    { label: 'Partial Fit', count: 52, percentage: 41, icon: AlertCircle, color: 'text-yellow-600', bg: 'bg-yellow-50' },
    { label: 'Not a Fit', count: 30, percentage: 24, icon: XCircle, color: 'text-red-600', bg: 'bg-red-50' },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500 mt-1">Welcome back! Here's what's happening.</p>
        </div>
        <div className="flex gap-3">
          <Link to="/screening">
            <Button>
              <FileSearch className="w-4 h-4" />
              Screen Candidate
            </Button>
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card hover className="group">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Total Candidates</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stats.totalCandidates}</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-primary-50 flex items-center justify-center group-hover:bg-primary-100 transition-colors">
                <Users className="w-6 h-6 text-primary-600" />
              </div>
            </div>
            <div className="flex items-center gap-1 mt-4 text-sm text-green-600">
              <TrendingUp className="w-4 h-4" />
              <span>12% from last month</span>
            </div>
          </CardContent>
        </Card>

        <Card hover className="group">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Active Jobs</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stats.activeJobs}</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-blue-50 flex items-center justify-center group-hover:bg-blue-100 transition-colors">
                <Briefcase className="w-6 h-6 text-blue-600" />
              </div>
            </div>
            <Link to="/jobs" className="flex items-center gap-1 mt-4 text-sm text-primary-600 hover:underline">
              View all jobs
              <ArrowRight className="w-4 h-4" />
            </Link>
          </CardContent>
        </Card>

        <Card hover className="group">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Pending Screenings</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stats.pendingScreenings}</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-yellow-50 flex items-center justify-center group-hover:bg-yellow-100 transition-colors">
                <FileSearch className="w-6 h-6 text-yellow-600" />
              </div>
            </div>
            <Link to="/screening" className="flex items-center gap-1 mt-4 text-sm text-primary-600 hover:underline">
              Start screening
              <ArrowRight className="w-4 h-4" />
            </Link>
          </CardContent>
        </Card>

        <Card hover className="group">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Chat Sessions</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stats.chatSessions}</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-purple-50 flex items-center justify-center group-hover:bg-purple-100 transition-colors">
                <MessageCircle className="w-6 h-6 text-purple-600" />
              </div>
            </div>
            <Link to="/chatbot" className="flex items-center gap-1 mt-4 text-sm text-primary-600 hover:underline">
              Open chatbot
              <ArrowRight className="w-4 h-4" />
            </Link>
          </CardContent>
        </Card>
      </div>

      {/* Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Classification Distribution */}
        <Card className="lg:col-span-2">
          <CardContent className="p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Candidate Classification</h2>
            <div className="grid grid-cols-3 gap-4">
              {classificationData.map((item) => (
                <div key={item.label} className={`p-4 rounded-xl ${item.bg}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <item.icon className={`w-5 h-5 ${item.color}`} />
                    <span className={`text-sm font-medium ${item.color}`}>{item.label}</span>
                  </div>
                  <p className="text-2xl font-bold text-gray-900">{item.count}</p>
                  <p className="text-sm text-gray-500">{item.percentage}% of total</p>
                </div>
              ))}
            </div>
            <div className="mt-6">
              <div className="h-3 bg-gray-100 rounded-full overflow-hidden flex">
                <div className="bg-green-500 h-full" style={{ width: '35%' }} />
                <div className="bg-yellow-500 h-full" style={{ width: '41%' }} />
                <div className="bg-red-500 h-full" style={{ width: '24%' }} />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Recent Activity */}
        <Card>
          <CardContent className="p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Activity</h2>
            <div className="space-y-4">
              {recentActivity.map((activity, i) => (
                <div key={i} className="flex items-start gap-3">
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                      activity.type === 'screening'
                        ? 'bg-green-50'
                        : activity.type === 'job'
                        ? 'bg-blue-50'
                        : 'bg-purple-50'
                    }`}
                  >
                    {activity.type === 'screening' && <FileSearch className="w-4 h-4 text-green-600" />}
                    {activity.type === 'job' && <Briefcase className="w-4 h-4 text-blue-600" />}
                    {activity.type === 'chat' && <MessageCircle className="w-4 h-4 text-purple-600" />}
                  </div>
                  <div>
                    <p className="text-sm text-gray-700">{activity.message}</p>
                    <p className="text-xs text-gray-400 mt-0.5">{activity.time}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardContent className="p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Link to="/screening">
              <div className="p-4 rounded-lg border border-gray-200 hover:border-primary-300 hover:bg-primary-50 transition-all cursor-pointer group">
                <FileSearch className="w-6 h-6 text-primary-600 mb-2" />
                <h3 className="font-medium text-gray-900 group-hover:text-primary-700">Screen Resume</h3>
                <p className="text-sm text-gray-500 mt-1">Upload and analyze resumes</p>
              </div>
            </Link>
            <Link to="/jobs">
              <div className="p-4 rounded-lg border border-gray-200 hover:border-blue-300 hover:bg-blue-50 transition-all cursor-pointer group">
                <Briefcase className="w-6 h-6 text-blue-600 mb-2" />
                <h3 className="font-medium text-gray-900 group-hover:text-blue-700">Create Job</h3>
                <p className="text-sm text-gray-500 mt-1">Post a new job opening</p>
              </div>
            </Link>
            <Link to="/chatbot">
              <div className="p-4 rounded-lg border border-gray-200 hover:border-purple-300 hover:bg-purple-50 transition-all cursor-pointer group">
                <MessageCircle className="w-6 h-6 text-purple-600 mb-2" />
                <h3 className="font-medium text-gray-900 group-hover:text-purple-700">HR Chatbot</h3>
                <p className="text-sm text-gray-500 mt-1">Ask HR-related questions</p>
              </div>
            </Link>
            <Link to="/analytics">
              <div className="p-4 rounded-lg border border-gray-200 hover:border-green-300 hover:bg-green-50 transition-all cursor-pointer group">
                <TrendingUp className="w-6 h-6 text-green-600 mb-2" />
                <h3 className="font-medium text-gray-900 group-hover:text-green-700">View Analytics</h3>
                <p className="text-sm text-gray-500 mt-1">See screening statistics</p>
              </div>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
