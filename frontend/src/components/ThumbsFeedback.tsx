/**
 * Thumbs Up/Down Feedback Component
 * 
 * Used for collecting feedback on AI responses for self-learning.
 * Works with:
 * - FAQ Chatbot (Candidate Portal)
 * - Policy Chatbot (HR Portal)
 * - Question Recommender (HR Portal)
 */
import { useState } from 'react'
import { ThumbsUp, ThumbsDown, Loader2, Check } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface ThumbsFeedbackProps {
  logId?: number
  query: string
  response: string
  onSubmit: (thumbsUp: boolean, feedbackText?: string) => Promise<void>
  size?: 'sm' | 'md' | 'lg'
  showLabels?: boolean
  className?: string
}

export function ThumbsFeedback({
  logId,
  query,
  response,
  onSubmit,
  size = 'md',
  showLabels = false,
  className,
}: ThumbsFeedbackProps) {
  const [selectedFeedback, setSelectedFeedback] = useState<'up' | 'down' | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSubmitted, setIsSubmitted] = useState(false)
  const [showTextInput, setShowTextInput] = useState(false)
  const [feedbackText, setFeedbackText] = useState('')

  const iconSize = size === 'sm' ? 16 : size === 'md' ? 20 : 24

  const handleQuickFeedback = async (thumbsUp: boolean) => {
    setSelectedFeedback(thumbsUp ? 'up' : 'down')
    setIsSubmitting(true)
    
    try {
      await onSubmit(thumbsUp)
      setIsSubmitted(true)
    } catch (error) {
      console.error('Failed to submit feedback:', error)
      setSelectedFeedback(null)
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleDetailedFeedback = async (thumbsUp: boolean) => {
    setSelectedFeedback(thumbsUp ? 'up' : 'down')
    setIsSubmitting(true)
    
    try {
      await onSubmit(thumbsUp, feedbackText || undefined)
      setIsSubmitted(true)
      setShowTextInput(false)
    } catch (error) {
      console.error('Failed to submit feedback:', error)
      setSelectedFeedback(null)
    } finally {
      setIsSubmitting(false)
    }
  }

  if (isSubmitted) {
    return (
      <div className={cn("flex items-center gap-2 text-sm text-green-600", className)}>
        <Check className="h-4 w-4" />
        <span>Thank you for your feedback!</span>
      </div>
    )
  }

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <div className="flex items-center gap-2">
        {showLabels && (
          <span className="text-sm text-gray-500 mr-2">
            Was this helpful?
          </span>
        )}
        
        {/* Thumbs Up Button */}
        <button
          onClick={() => handleQuickFeedback(true)}
          disabled={isSubmitting}
          className={cn(
            "p-2 rounded-lg transition-all duration-200",
            selectedFeedback === 'up' 
              ? "bg-green-100 text-green-600" 
              : "hover:bg-gray-100 text-gray-500 hover:text-green-600",
            isSubmitting && "opacity-50 cursor-not-allowed"
          )}
          title="Helpful"
        >
          {isSubmitting && selectedFeedback === 'up' ? (
            <Loader2 className="animate-spin" size={iconSize} />
          ) : (
            <ThumbsUp size={iconSize} />
          )}
        </button>
        
        {/* Thumbs Down Button */}
        <button
          onClick={() => {
            setSelectedFeedback('down')
            setShowTextInput(true)
          }}
          disabled={isSubmitting}
          className={cn(
            "p-2 rounded-lg transition-all duration-200",
            selectedFeedback === 'down' 
              ? "bg-red-100 text-red-600" 
              : "hover:bg-gray-100 text-gray-500 hover:text-red-600",
            isSubmitting && "opacity-50 cursor-not-allowed"
          )}
          title="Not helpful"
        >
          {isSubmitting && selectedFeedback === 'down' ? (
            <Loader2 className="animate-spin" size={iconSize} />
          ) : (
            <ThumbsDown size={iconSize} />
          )}
        </button>
      </div>

      {/* Optional feedback text input when thumbs down is clicked */}
      {showTextInput && (
        <div className="flex flex-col gap-2 mt-2 p-3 bg-gray-50 rounded-lg">
          <textarea
            value={feedbackText}
            onChange={(e) => setFeedbackText(e.target.value)}
            placeholder="What could be improved? (optional)"
            className="w-full min-h-[80px] px-3 py-2 border border-gray-200 rounded-lg text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <div className="flex gap-2 justify-end">
            <button
              onClick={() => {
                setShowTextInput(false)
                setSelectedFeedback(null)
              }}
              className="px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={() => handleDetailedFeedback(false)}
              disabled={isSubmitting}
              className="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
            >
              {isSubmitting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                'Submit'
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

/**
 * Simple Inline Thumbs (just icons, no feedback form)
 */
export function InlineThumbsFeedback({
  onSubmit,
  size = 'sm',
  className,
}: {
  onSubmit: (thumbsUp: boolean) => Promise<void>
  size?: 'sm' | 'md'
  className?: string
}) {
  const [selected, setSelected] = useState<'up' | 'down' | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const handleClick = async (thumbsUp: boolean) => {
    if (selected !== null) return
    
    setIsLoading(true)
    setSelected(thumbsUp ? 'up' : 'down')
    
    try {
      await onSubmit(thumbsUp)
    } catch {
      setSelected(null)
    } finally {
      setIsLoading(false)
    }
  }

  const iconClass = size === 'sm' ? 'h-4 w-4' : 'h-5 w-5'

  return (
    <div className={cn("flex items-center gap-1", className)}>
      <button
        onClick={() => handleClick(true)}
        disabled={isLoading || selected !== null}
        className={cn(
          "p-1 rounded hover:bg-green-100 transition-colors",
          selected === 'up' && "text-green-600 bg-green-100"
        )}
        title="Helpful"
      >
        {isLoading && selected === 'up' ? (
          <Loader2 className={cn(iconClass, "animate-spin")} />
        ) : (
          <ThumbsUp className={iconClass} />
        )}
      </button>
      <button
        onClick={() => handleClick(false)}
        disabled={isLoading || selected !== null}
        className={cn(
          "p-1 rounded hover:bg-red-100 transition-colors",
          selected === 'down' && "text-red-600 bg-red-100"
        )}
        title="Not Helpful"
      >
        {isLoading && selected === 'down' ? (
          <Loader2 className={cn(iconClass, "animate-spin")} />
        ) : (
          <ThumbsDown className={iconClass} />
        )}
      </button>
    </div>
  )
}

export default ThumbsFeedback
