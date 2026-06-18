import type { User } from './user'

export interface Review {
  id: number
  user_id: number
  course_id: number
  rating: number
  comment: string
  created_at: string
  updated_at: string
  user?: User
}

export interface ReviewCreate {
  rating: number
  comment: string
}

export interface ReviewUpdate {
  rating?: number
  comment?: string
}

export interface ReviewSummary {
  average_rating: number
  total_count: number
}

export interface ReviewQuery {
  page?: number
  size?: number
}
