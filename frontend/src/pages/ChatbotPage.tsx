import { useState, useRef, useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Card, CardContent } from '@/components/ui/Card'
import Button from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import StarRating from '@/components/StarRating'
import { InlineThumbsFeedback } from '@/components/ThumbsFeedback'
import { chatbotApi, feedbackApi, ChatMessage, ChatResponse } from '@/lib/api'
import { cn, formatPercentage } from '@/lib/utils'
import {
  MessageCircle,
  Send,
  Bot,
  User,
  AlertTriangle,
  RefreshCw,
  Info,
} from 'lucide-react'
import toast from 'react-hot-toast'

// Extended message type to track query for feedback
interface TrackedMessage extends ChatMessage {
  query?: string  // Original query for this response
  logId?: number  // Log ID from backend for feedback
}

export default function ChatbotPage() {
  const [messages, setMessages] = useState<TrackedMessage[]>([])
  const [input, setInput] = useState('')
  const [sessionToken, setSessionToken] = useState<string | null>(null)
  const [feedbackMessageId, setFeedbackMessageId] = useState<number | null>(null)
  const [lastQuery, setLastQuery] = useState<string>('')  // Track last query for feedback
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const chatMutation = useMutation({
    mutationFn: async (query: string) => {
      setLastQuery(query)  // Store query for feedback
      return chatbotApi.askHR(query)
    },
    onSuccess: (data: ChatResponse) => {
      const assistantMessage: TrackedMessage = {
        role: 'assistant',
        content: data.answer,
        confidence: data.confidence,
        sources: data.sources,
        guardrail_triggered: data.guardrail_triggered,
        id: data.message_id,
        query: lastQuery,  // Store the query with the response
        logId: data.message_id,  // Backend returns log_id as message_id
      }
      setMessages((prev) => [...prev, assistantMessage])
      
      if (data.session_token) {
        setSessionToken(data.session_token)
      }
    },
    onError: () => {
      toast.error('Failed to get response. Please try again.')
    },
  })

  const handleSend = () => {
    if (!input.trim() || chatMutation.isPending) return

    const userMessage: TrackedMessage = {
      role: 'user',
      content: input.trim(),
    }
    setMessages((prev) => [...prev, userMessage])
    setLastQuery(input.trim())  // Store before mutating
    chatMutation.mutate(input.trim())
    setInput('')
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleRate = async (messageId: number, rating: number) => {
    try {
      await chatbotApi.rateMessage(messageId, rating)
      setFeedbackMessageId(null)
      toast.success('Thank you for your feedback!')
    } catch {
      toast.error('Failed to submit rating')
    }
  }

  const clearChat = () => {
    setMessages([])
    setSessionToken(null)
  }

  const suggestedQuestions = [
    'What is the leave policy?',
    'How do I apply for work from home?',
    'What are the health insurance benefits?',
    'How do performance reviews work?',
  ]

  return (
    <div className="h-[calc(100vh-theme(spacing.32))] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <MessageCircle className="w-7 h-7 text-primary-600" />
            HR Chatbot
          </h1>
          <p className="text-gray-500 mt-1">
            Ask me anything about HR policies, benefits, and procedures
          </p>
        </div>
        {messages.length > 0 && (
          <Button variant="outline" size="sm" onClick={clearChat}>
            <RefreshCw className="w-4 h-4" />
            Clear Chat
          </Button>
        )}
      </div>

      {/* Chat Container */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-16 h-16 rounded-full bg-primary-50 flex items-center justify-center mb-4">
                <Bot className="w-8 h-8 text-primary-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                How can I help you today?
              </h3>
              <p className="text-sm text-gray-500 max-w-md mb-6">
                I can answer questions about company policies, benefits, leave management,
                and other HR-related topics.
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                {suggestedQuestions.map((question) => (
                  <button
                    key={question}
                    onClick={() => {
                      setInput(question)
                    }}
                    className="px-4 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-full transition-colors"
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={cn(
                    'flex gap-3 animate-fade-in',
                    message.role === 'user' ? 'justify-end' : 'justify-start'
                  )}
                >
                  {message.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center flex-shrink-0">
                      <Bot className="w-4 h-4 text-primary-600" />
                    </div>
                  )}
                  
                  <div
                    className={cn(
                      'max-w-[75%]',
                      message.role === 'user' ? 'order-first' : ''
                    )}
                  >
                    <div
                      className={cn(
                        message.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-assistant'
                      )}
                    >
                      {message.guardrail_triggered && (
                        <div className="flex items-center gap-2 text-yellow-600 text-sm mb-2">
                          <AlertTriangle className="w-4 h-4" />
                          <span>I can only answer HR-related questions</span>
                        </div>
                      )}
                      <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                    </div>
                    
                    {message.role === 'assistant' && (
                      <div className="flex items-center gap-4 mt-2 px-1">
                        {message.confidence !== undefined && (
                          <span className="text-xs text-gray-400">
                            Confidence: {formatPercentage(message.confidence)}
                          </span>
                        )}
                        {message.sources && message.sources.length > 0 && (
                          <div className="flex items-center gap-1 text-xs text-gray-400">
                            <Info className="w-3 h-3" />
                            {message.sources.length} source(s)
                          </div>
                        )}
                        
                        {/* Thumbs Up/Down Feedback for Self-Learning */}
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-gray-400">Helpful?</span>
                          <InlineThumbsFeedback
                            onSubmit={async (thumbsUp) => {
                              try {
                                await feedbackApi.submitPolicyThumbs({
                                  log_id: message.logId,
                                  query: message.query || '',
                                  response: message.content,
                                  thumbs_up: thumbsUp,
                                })
                                toast.success(thumbsUp ? '👍 Thanks!' : '👎 Thanks for the feedback!')
                              } catch {
                                toast.error('Failed to submit feedback')
                                throw new Error('Feedback failed')
                              }
                            }}
                            size="sm"
                          />
                        </div>
                        
                        {/* Star Rating (legacy) */}
                        {message.id && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-gray-400">Rate:</span>
                            <StarRating
                              rating={0}
                              onChange={(r) => handleRate(message.id!, r)}
                              size="sm"
                            />
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                  
                  {message.role === 'user' && (
                    <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0">
                      <User className="w-4 h-4 text-gray-600" />
                    </div>
                  )}
                </div>
              ))}
              
              {chatMutation.isPending && (
                <div className="flex gap-3 justify-start animate-fade-in">
                  <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                    <Bot className="w-4 h-4 text-primary-600" />
                  </div>
                  <div className="chat-bubble-assistant">
                    <div className="flex items-center gap-1">
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                </div>
              )}
              
              <div ref={messagesEndRef} />
            </>
          )}
        </CardContent>

        {/* Input Area */}
        <div className="border-t border-gray-100 p-4">
          <div className="flex gap-3">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Type your question..."
              className="flex-1"
              disabled={chatMutation.isPending}
            />
            <Button
              onClick={handleSend}
              disabled={!input.trim() || chatMutation.isPending}
              isLoading={chatMutation.isPending}
            >
              <Send className="w-4 h-4" />
            </Button>
          </div>
          <p className="text-xs text-gray-400 mt-2 text-center">
            Powered by fine-tuned FLAN-T5 model
          </p>
        </div>
      </Card>
    </div>
  )
}
