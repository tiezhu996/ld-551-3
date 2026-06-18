import { defineStore } from 'pinia'
import { ref } from 'vue'
import { CourseStatus } from '@/constants/enums'
import type { Chapter } from '@/types/chapter'
import type { Course, CourseQuery } from '@/types/course'
import type { Review, ReviewCreate, ReviewSummary, ReviewUpdate } from '@/types/review'
import request from '@/utils/request'

interface PageResult<T> {
  total: number
  page: number
  size: number
  items: T[]
}

export const useCourseStore = defineStore('course', () => {
  const courses = ref<Course[]>([])
  const currentCourse = ref<Course | null>(null)
  const chapters = ref<Chapter[]>([])
  const reviews = ref<Review[]>([])
  const reviewSummary = ref<ReviewSummary | null>(null)
  const myReview = ref<Review | null>(null)
  const reviewsTotal = ref(0)
  const total = ref(0)
  const loading = ref(false)
  const reviewsLoading = ref(false)

  async function fetchCourses(query: CourseQuery = {}) {
    loading.value = true
    try {
      const data = await request.get<unknown, PageResult<Course>>('/courses', { params: query })
      courses.value = data.items
      total.value = data.total
    } finally {
      loading.value = false
    }
  }

  async function fetchCourse(id: number) {
    currentCourse.value = await request.get<unknown, Course>(`/courses/${id}`)
    chapters.value = currentCourse.value.chapters || []
  }

  async function fetchChapters(id: number) {
    chapters.value = await request.get<unknown, Chapter[]>(`/courses/${id}/chapters`)
  }

  async function createCourse(payload: Partial<Course>) {
    return request.post<unknown, Course>('/courses', payload)
  }

  async function updateStatus(courseId: number, status: CourseStatus) {
    return request.patch<unknown, Course>(`/courses/${courseId}/status`, { status })
  }

  async function fetchReviews(courseId: number, page = 1, size = 10) {
    reviewsLoading.value = true
    try {
      const data = await request.get<unknown, PageResult<Review>>(`/courses/${courseId}/reviews`, { params: { page, size } })
      reviews.value = data.items
      reviewsTotal.value = data.total
    } finally {
      reviewsLoading.value = false
    }
  }

  async function fetchReviewSummary(courseId: number) {
    reviewSummary.value = await request.get<unknown, ReviewSummary>(`/courses/${courseId}/reviews/summary`)
  }

  async function fetchMyReview(courseId: number) {
    try {
      myReview.value = await request.get<unknown, Review | null>(`/courses/${courseId}/reviews/my`)
    } catch (e) {
      myReview.value = null
    }
  }

  async function createReview(courseId: number, payload: ReviewCreate) {
    const review = await request.post<unknown, Review>(`/courses/${courseId}/reviews`, payload)
    myReview.value = review
    await fetchReviewSummary(courseId)
    await fetchReviews(courseId)
    if (currentCourse.value) {
      currentCourse.value.rating = reviewSummary.value?.average_rating || 0
    }
    return review
  }

  async function updateReview(reviewId: number, payload: ReviewUpdate) {
    const review = await request.put<unknown, Review>(`/courses/reviews/${reviewId}`, payload)
    myReview.value = review
    if (currentCourse.value) {
      await fetchReviewSummary(currentCourse.value.id)
      currentCourse.value.rating = reviewSummary.value?.average_rating || 0
    }
    return review
  }

  async function deleteReview(reviewId: number) {
    await request.delete(`/courses/reviews/${reviewId}`)
    myReview.value = null
    if (currentCourse.value) {
      await fetchReviewSummary(currentCourse.value.id)
      currentCourse.value.rating = reviewSummary.value?.average_rating || 0
      await fetchReviews(currentCourse.value.id)
    }
  }

  return {
    courses,
    currentCourse,
    chapters,
    reviews,
    reviewSummary,
    myReview,
    total,
    reviewsTotal,
    loading,
    reviewsLoading,
    fetchCourses,
    fetchCourse,
    fetchChapters,
    createCourse,
    updateStatus,
    fetchReviews,
    fetchReviewSummary,
    fetchMyReview,
    createReview,
    updateReview,
    deleteReview
  }
})
