import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import {
  BarChart3,
  TrendingUp,
  Users,
  CheckCircle,
  AlertCircle,
  XCircle,
  Star,
  Target,
} from 'lucide-react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  Legend,
} from 'recharts'

export default function AnalyticsPage() {
  // In production, these would come from the API
  const classificationData = [
    { name: 'Good Fit', value: 45, color: '#22c55e' },
    { name: 'Partial Fit', value: 52, color: '#eab308' },
    { name: 'Not a Fit', value: 30, color: '#ef4444' },
  ]

  const dailyScreenings = [
    { date: 'Mon', screenings: 12, passed: 5 },
    { date: 'Tue', screenings: 18, passed: 8 },
    { date: 'Wed', screenings: 15, passed: 6 },
    { date: 'Thu', screenings: 22, passed: 10 },
    { date: 'Fri', screenings: 28, passed: 12 },
    { date: 'Sat', screenings: 8, passed: 3 },
    { date: 'Sun', screenings: 5, passed: 2 },
  ]

  const topSkills = [
    { skill: 'Python', count: 78 },
    { skill: 'JavaScript', count: 65 },
    { skill: 'React', count: 54 },
    { skill: 'SQL', count: 48 },
    { skill: 'AWS', count: 42 },
    { skill: 'Docker', count: 35 },
    { skill: 'Machine Learning', count: 28 },
    { skill: 'Node.js', count: 25 },
  ]

  const feedbackStats = {
    totalFeedback: 156,
    averageRating: 4.2,
    accuracyRate: 87,
    improvementFromFeedback: 12,
  }

  const monthlyTrend = [
    { month: 'Jan', candidates: 45, accuracy: 82 },
    { month: 'Feb', candidates: 52, accuracy: 84 },
    { month: 'Mar', candidates: 68, accuracy: 85 },
    { month: 'Apr', candidates: 75, accuracy: 87 },
    { month: 'May', candidates: 82, accuracy: 88 },
    { month: 'Jun', candidates: 95, accuracy: 89 },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <BarChart3 className="w-7 h-7 text-primary-600" />
          Analytics Dashboard
        </h1>
        <p className="text-gray-500 mt-1">
          Insights and metrics from your recruitment screening
        </p>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Total Screenings</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">127</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-primary-50 flex items-center justify-center">
                <Users className="w-6 h-6 text-primary-600" />
              </div>
            </div>
            <div className="flex items-center gap-1 mt-4 text-sm text-green-600">
              <TrendingUp className="w-4 h-4" />
              <span>18% from last month</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Accuracy Rate</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{feedbackStats.accuracyRate}%</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-green-50 flex items-center justify-center">
                <Target className="w-6 h-6 text-green-600" />
              </div>
            </div>
            <div className="flex items-center gap-1 mt-4 text-sm text-green-600">
              <TrendingUp className="w-4 h-4" />
              <span>+{feedbackStats.improvementFromFeedback}% improvement</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Avg. Rating</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{feedbackStats.averageRating}</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-yellow-50 flex items-center justify-center">
                <Star className="w-6 h-6 text-yellow-600" />
              </div>
            </div>
            <p className="text-sm text-gray-500 mt-4">
              Based on {feedbackStats.totalFeedback} ratings
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Pass Rate</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">35%</p>
              </div>
              <div className="w-12 h-12 rounded-full bg-blue-50 flex items-center justify-center">
                <CheckCircle className="w-6 h-6 text-blue-600" />
              </div>
            </div>
            <p className="text-sm text-gray-500 mt-4">
              Good fit candidates
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Classification Distribution */}
        <Card>
          <CardHeader>
            <CardTitle>Candidate Classification</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={classificationData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {classificationData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Daily Screenings */}
        <Card>
          <CardHeader>
            <CardTitle>Weekly Screenings</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dailyScreenings}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="screenings" fill="#3b82f6" name="Total" />
                  <Bar dataKey="passed" fill="#22c55e" name="Passed" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Second Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Skills */}
        <Card>
          <CardHeader>
            <CardTitle>Most Common Skills</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topSkills} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis dataKey="skill" type="category" width={100} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#8b5cf6" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Trend Over Time */}
        <Card>
          <CardHeader>
            <CardTitle>Monthly Trend</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={monthlyTrend}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" domain={[70, 100]} />
                  <Tooltip />
                  <Legend />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="candidates"
                    stroke="#3b82f6"
                    name="Candidates"
                    strokeWidth={2}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="accuracy"
                    stroke="#22c55e"
                    name="Accuracy %"
                    strokeWidth={2}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Feedback Impact */}
      <Card>
        <CardHeader>
          <CardTitle>Feedback-Driven Improvement</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-4 bg-green-50 rounded-xl">
              <div className="flex items-center gap-2 mb-2">
                <CheckCircle className="w-5 h-5 text-green-600" />
                <h4 className="font-medium text-green-800">Positive Feedback</h4>
              </div>
              <p className="text-2xl font-bold text-green-700">89%</p>
              <p className="text-sm text-green-600 mt-1">of responses rated 4+ stars</p>
            </div>
            <div className="p-4 bg-yellow-50 rounded-xl">
              <div className="flex items-center gap-2 mb-2">
                <AlertCircle className="w-5 h-5 text-yellow-600" />
                <h4 className="font-medium text-yellow-800">Training Data Collected</h4>
              </div>
              <p className="text-2xl font-bold text-yellow-700">234</p>
              <p className="text-sm text-yellow-600 mt-1">examples from feedback</p>
            </div>
            <div className="p-4 bg-blue-50 rounded-xl">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-5 h-5 text-blue-600" />
                <h4 className="font-medium text-blue-800">Model Iterations</h4>
              </div>
              <p className="text-2xl font-bold text-blue-700">3</p>
              <p className="text-sm text-blue-600 mt-1">fine-tuning cycles completed</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
