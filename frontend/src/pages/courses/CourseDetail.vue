<template>
  <section class="page" v-if="course">
    <div class="detail-head">
      <img :src="course.cover_image" :alt="course.title" />
      <div>
        <el-tag>{{ course.category }}</el-tag>
        <h1>{{ course.title }}</h1>
        <p>{{ course.description }}</p>
        <div class="detail-meta">
          <span>{{ course.instructor?.name }}</span>
          <span>{{ formatMinutes(course.total_duration) }}</span>
          <span>评分 {{ course.rating }}</span>
        </div>
        <strong class="price">{{ formatMoney(course.price) }}</strong>
        <div class="actions">
          <el-button type="primary" @click="buy">立即购买</el-button>
          <el-button @click="$router.push(`/learn/${course.id}`)">继续学习</el-button>
        </div>
      </div>
    </div>
    <el-tabs>
      <el-tab-pane label="大纲">
        <ChapterTree :chapters="chapters" />
      </el-tab-pane>
      <el-tab-pane label="介绍">
        <article class="rich-text">{{ course.description }}</article>
      </el-tab-pane>
      <el-tab-pane label="评价">
        <div class="review-section">
          <div class="review-summary">
            <div class="score-block">
              <span class="score-number">{{ reviewSummary?.average_rating || 0 }}</span>
              <div class="stars">
                <el-rate :model-value="reviewSummary?.average_rating || 0" disabled show-score text-color="#ff9900" />
              </div>
              <span class="review-count">共 {{ reviewSummary?.total_count || 0 }} 条评价</span>
            </div>
          </div>

          <div v-if="canReview && !myReview" class="review-form">
            <h4>发表评价</h4>
            <el-form :model="reviewForm" label-width="60px">
              <el-form-item label="评分">
                <el-rate v-model="reviewForm.rating" :max="5" />
              </el-form-item>
              <el-form-item label="评语">
                <el-input
                  v-model="reviewForm.comment"
                  type="textarea"
                  :rows="4"
                  placeholder="分享你的学习体验..."
                  maxlength="1000"
                  show-word-limit
                />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :loading="submitting" @click="submitReview">提交评价</el-button>
              </el-form-item>
            </el-form>
          </div>

          <div v-else-if="myReview" class="my-review">
            <h4>我的评价</h4>
            <div class="review-item mine">
              <div class="review-header">
                <span class="reviewer">{{ authStore.user?.name || '我' }}</span>
                <el-rate :model-value="myReview.rating" disabled size="small" />
              </div>
              <p class="review-content">{{ myReview.comment || '暂无评语' }}</p>
              <div class="review-footer">
                <span class="review-time">{{ formatDate(myReview.created_at) }}</span>
                <div class="review-actions">
                  <el-button type="primary" link @click="openEditDialog">修改</el-button>
                  <el-button type="danger" link @click="handleDelete">删除</el-button>
                </div>
              </div>
            </div>
          </div>

          <div v-if="!isLoggedIn" class="review-tip">
            <el-alert title="登录后可发表评价" type="info" show-icon />
          </div>
          <div v-else-if="!isEnrolled && !myReview" class="review-tip">
            <el-alert title="购买课程后即可发表评价" type="info" show-icon />
          </div>

          <div class="review-list">
            <h4>全部评价</h4>
            <div v-loading="reviewsLoading" class="reviews-container">
              <div v-if="reviews.length === 0 && !reviewsLoading" class="empty-reviews">
                <el-empty description="暂无评价" />
              </div>
              <div v-for="review in reviews" :key="review.id" class="review-item">
                <div class="review-header">
                  <span class="reviewer">{{ review.user?.name || '匿名用户' }}</span>
                  <el-rate :model-value="review.rating" disabled size="small" />
                </div>
                <p class="review-content">{{ review.comment || '暂无评语' }}</p>
                <div class="review-footer">
                  <span class="review-time">{{ formatDate(review.created_at) }}</span>
                </div>
              </div>
            </div>
            <div v-if="reviewsTotal > 0" class="pagination">
              <el-pagination
                v-model:current-page="reviewPage"
                :page-size="reviewSize"
                :total="reviewsTotal"
                layout="prev, pager, next"
                @current-change="handleReviewPageChange"
              />
            </div>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="showEditDialog" title="修改评价" width="500px">
      <el-form :model="editForm" label-width="60px">
        <el-form-item label="评分">
          <el-rate v-model="editForm.rating" :max="5" />
        </el-form-item>
        <el-form-item label="评语">
          <el-input
            v-model="editForm.comment"
            type="textarea"
            :rows="4"
            placeholder="分享你的学习体验..."
            maxlength="1000"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" :loading="editLoading" @click="handleEditSubmit">确定</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import ChapterTree from '@/components/ChapterTree.vue'
import { useCourseStore } from '@/stores/courseStore'
import { useOrderStore } from '@/stores/orderStore'
import { useAuthStore } from '@/stores/authStore'
import { useEnrollmentStore } from '@/stores/enrollmentStore'
import { formatMinutes, formatMoney } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const courseStore = useCourseStore()
const orderStore = useOrderStore()
const authStore = useAuthStore()
const enrollmentStore = useEnrollmentStore()
const course = computed(() => courseStore.currentCourse)
const chapters = computed(() => courseStore.chapters)
const reviews = computed(() => courseStore.reviews)
const reviewSummary = computed(() => courseStore.reviewSummary)
const myReview = computed(() => courseStore.myReview)
const reviewsLoading = computed(() => courseStore.reviewsLoading)
const reviewsTotal = computed(() => courseStore.reviewsTotal)

const isLoggedIn = computed(() => !!authStore.token)
const isEnrolled = ref(false)
const canReview = computed(() => isLoggedIn.value && isEnrolled.value)

const reviewForm = ref({
  rating: 5,
  comment: ''
})
const submitting = ref(false)
const reviewPage = ref(1)
const reviewSize = ref(10)
const showEditDialog = ref(false)
const editForm = ref({
  rating: 5,
  comment: ''
})
const editLoading = ref(false)

async function buy() {
  if (!course.value) return
  if (Number(course.value.price) === 0) {
    ElMessage.success('免费课程可直接进入学习')
    router.push(`/learn/${course.value.id}`)
    return
  }
  const order = await orderStore.createOrder(course.value.id)
  await orderStore.payOrder(order.id)
  ElMessage.success('支付成功，已注册课程')
  isEnrolled.value = true
  await loadReviewData()
  router.push(`/learn/${course.value.id}`)
}

async function submitReview() {
  if (!course.value) return
  if (reviewForm.value.rating < 1 || reviewForm.value.rating > 5) {
    ElMessage.warning('请选择评分')
    return
  }
  submitting.value = true
  try {
    await courseStore.createReview(course.value.id, {
      rating: reviewForm.value.rating,
      comment: reviewForm.value.comment
    })
    ElMessage.success('评价提交成功')
    reviewForm.value = { rating: 5, comment: '' }
  } finally {
    submitting.value = false
  }
}

async function handleDelete() {
  if (!myReview.value) return
  try {
    await ElMessageBox.confirm('确定要删除这条评价吗？', '提示', {
      type: 'warning'
    })
    await courseStore.deleteReview(myReview.value.id)
    ElMessage.success('删除成功')
  } catch {
  }
}

function openEditDialog() {
  if (!myReview.value) return
  editForm.value = {
    rating: myReview.value.rating,
    comment: myReview.value.comment
  }
  showEditDialog.value = true
}

async function handleEditSubmit() {
  if (!myReview.value) return
  editLoading.value = true
  try {
    await courseStore.updateReview(myReview.value.id, {
      rating: editForm.value.rating,
      comment: editForm.value.comment
    })
    ElMessage.success('修改成功')
    showEditDialog.value = false
  } finally {
    editLoading.value = false
  }
}

function handleReviewPageChange(page: number) {
  reviewPage.value = page
  if (course.value) {
    courseStore.fetchReviews(course.value.id, page, reviewSize.value)
  }
}

function formatDate(dateStr: string) {
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

async function checkEnrollment() {
  if (!course.value || !isLoggedIn.value) {
    isEnrolled.value = false
    return
  }
  try {
    await enrollmentStore.fetchProgress(course.value.id)
    isEnrolled.value = true
  } catch {
    isEnrolled.value = false
  }
}

async function loadReviewData() {
  if (!course.value) return
  await Promise.all([
    courseStore.fetchReviewSummary(course.value.id),
    courseStore.fetchReviews(course.value.id, reviewPage.value, reviewSize.value)
  ])
  if (isLoggedIn.value) {
    await courseStore.fetchMyReview(course.value.id)
  }
}

watch(() => route.params.id, () => {
  if (course.value) {
    reviewPage.value = 1
    loadReviewData()
    checkEnrollment()
  }
})

onMounted(async () => {
  await courseStore.fetchCourse(Number(route.params.id))
  await loadReviewData()
  if (isLoggedIn.value) {
    await checkEnrollment()
  }
})
</script>

<style scoped>
.detail-head {
  display: grid;
  grid-template-columns: 420px 1fr;
  gap: 28px;
  padding: 20px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  margin-bottom: 20px;
}

.detail-head img {
  width: 100%;
  aspect-ratio: 16 / 10;
  object-fit: cover;
  border-radius: 8px;
}

.detail-meta,
.actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.price {
  display: block;
  margin: 16px 0;
  font-size: 28px;
  color: #b45309;
}

.rich-text {
  line-height: 1.8;
  background: #fff;
  padding: 18px;
  border-radius: 8px;
}

.review-section {
  display: grid;
  gap: 20px;
}

.review-summary {
  background: #fff;
  padding: 24px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
}

.score-block {
  display: flex;
  align-items: center;
  gap: 20px;
}

.score-number {
  font-size: 48px;
  font-weight: bold;
  color: #f59e0b;
  line-height: 1;
}

.stars {
  display: flex;
  align-items: center;
}

.review-count {
  color: #6b7280;
  font-size: 14px;
}

.review-form,
.my-review,
.review-list {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
}

.review-form h4,
.my-review h4,
.review-list h4 {
  margin: 0 0 16px 0;
  font-size: 16px;
}

.review-tip {
  margin-bottom: 8px;
}

.reviews-container {
  min-height: 100px;
}

.review-item {
  padding: 16px 0;
  border-bottom: 1px solid #f3f4f6;
}

.review-item:last-child {
  border-bottom: none;
}

.review-item.mine {
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
  border-bottom: none;
}

.review-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.reviewer {
  font-weight: 500;
  color: #1f2937;
}

.review-content {
  margin: 0 0 8px 0;
  color: #4b5563;
  line-height: 1.6;
}

.review-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.review-time {
  font-size: 12px;
  color: #9ca3af;
}

.review-actions {
  display: flex;
  gap: 8px;
}

.empty-reviews {
  padding: 40px 0;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
