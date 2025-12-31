import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(date: string | Date): string {
  return new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }).format(new Date(date))
}

export function formatDateTime(date: string | Date): string {
  return new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(date))
}

export function formatPercentage(value: number): string {
  return `${Math.round(value * 100)}%`
}

export function truncate(str: string, length: number): string {
  if (str.length <= length) return str
  return str.slice(0, length) + '...'
}

export function getClassificationColor(classification: string): string {
  switch (classification) {
    case 'good_fit':
      return 'text-green-600 bg-green-50 border-green-200'
    case 'partial_fit':
      return 'text-yellow-600 bg-yellow-50 border-yellow-200'
    case 'bad_fit':
      return 'text-red-600 bg-red-50 border-red-200'
    default:
      return 'text-gray-600 bg-gray-50 border-gray-200'
  }
}

export function getClassificationLabel(classification: string): string {
  switch (classification) {
    case 'good_fit':
      return 'Good Fit'
    case 'partial_fit':
      return 'Partial Fit'
    case 'bad_fit':
      return 'Not a Fit'
    default:
      return 'Unknown'
  }
}

export function getStatusColor(status: string): string {
  switch (status) {
    case 'selected':
      return 'text-green-600 bg-green-50'
    case 'rejected':
      return 'text-red-600 bg-red-50'
    case 'interview_scheduled':
      return 'text-blue-600 bg-blue-50'
    case 'screening':
      return 'text-yellow-600 bg-yellow-50'
    case 'pending':
    default:
      return 'text-gray-600 bg-gray-50'
  }
}
