<template>
  <div class="statistics">
    <!-- 修改点 1：添加 left-text="返回" -->
    <van-nav-bar title="浏览量统计" left-text="返回" left-arrow @click-left="goBack" fixed />

    <div class="content" style="padding-top: 46px;">
      <!-- 时间范围选择 -->
      <van-cell-group inset>
        <van-field label="统计周期" v-model="selectedDays">
          <template #input>
            <van-picker
              :columns="dayOptions"
              @confirm="onDayConfirm"
              show-toolbar
            />
          </template>
        </van-field>
      </van-cell-group>

      <!-- 总览卡片 -->
      <div class="overview-cards">
        <van-card>
          <template #num>
            <span class="number">{{ statistics.totalViews || 0 }}</span>
          </template>
          <template #title>
            <span class="label">总浏览量</span>
          </template>
        </van-card>
        <van-card>
          <template #num>
            <span class="number">{{ statistics.avgViews || 0 }}</span>
          </template>
          <template #title>
            <span class="label">日均浏览量</span>
          </template>
        </van-card>
        <van-card>
          <template #num>
            <span class="number">{{ trendText }}</span>
          </template>
          <template #title>
            <span class="label">趋势</span>
          </template>
        </van-card>
      </div>

      <!-- 每日浏览量趋势图 -->
      <div class="chart-container">
        <h3 class="chart-title">每日浏览量趋势</h3>
        <div ref="dailyChartRef" class="chart"></div>
      </div>

      <!-- 分类浏览量占比 -->
      <div class="chart-container">
        <h3 class="chart-title">分类浏览量分布</h3>
        <div ref="categoryChartRef" class="chart"></div>
      </div>

      <!-- 热门新闻排行榜 -->
      <div class="hot-news-section">
        <h3 class="section-title">热门新闻 TOP 10</h3>
        <van-list>
          <van-cell
            v-for="(news, index) in hotNews"
            :key="news.id"
            :title="news.title"
            :label="`${news.views} 阅读 | ${news.author}`"
            @click="goToDetail(news.id)"
          >
            <template #icon>
              <span :class="['rank-badge', `rank-${index + 1}`]">
                {{ index + 1 }}
              </span>
            </template>
          </van-cell>
        </van-list>
      </div>
    </div>

    <!-- 修改点 2：添加底部导航栏 -->
    <tab-bar />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import * as echarts from 'echarts'
import { apiConfig } from '../config/api'
import TabBar from '../components/TabBar.vue' // 导入底部导航组件

const router = useRouter()
const selectedDays = ref('7')
const statistics = ref({})
const hotNews = ref([])
const dailyChartRef = ref(null)
const categoryChartRef = ref(null)
let dailyChart = null
let categoryChart = null

// 天数选项
const dayOptions = [
  { text: '最近7天', value: '7' },
  { text: '最近15天', value: '15' },
  { text: '最近30天', value: '30' },
  { text: '最近60天', value: '60' },
  { text: '最近90天', value: '90' }
]

// 趋势文本
const trendText = computed(() => {
  const trendMap = {
    rising: '↑ 上升',
    falling: '↓ 下降',
    stable: '→ 持平'
  }
  return trendMap[statistics.value.trend] || '-'
})

// 获取统计数据
const fetchStatistics = async () => {
  try {
    const [viewsRes, categoryRes, hotRes] = await Promise.all([
      axios.get(`${apiConfig.baseURL}/api/news/statistics/views`, {
        params: { days: parseInt(selectedDays.value) }
      }),
      axios.get(`${apiConfig.baseURL}/api/news/statistics/category-views`, {
        params: { days: parseInt(selectedDays.value) }
      }),
      axios.get(`${apiConfig.baseURL}/api/news/statistics/hot-news`, {
        params: { limit: 10 }
      })
    ])

    statistics.value = viewsRes.data.data
    hotNews.value = hotRes.data.data

    // 渲染图表
    await nextTick()
    renderDailyChart(viewsRes.data.data.dailyViews)
    renderCategoryChart(categoryRes.data.data.categories)
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

// 渲染每日浏览量趋势图
const renderDailyChart = (data) => {
  if (!dailyChartRef.value) return

  if (!dailyChart) {
    dailyChart = echarts.init(dailyChartRef.value)
  }

  const option = {
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: data.map(item => item.date.substring(5)),
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value',
      name: '浏览量'
    },
    series: [
      {
        data: data.map(item => item.views),
        type: 'line',
        smooth: true,
        itemStyle: {
          color: '#1989fa'
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(25, 137, 250, 0.3)' },
              { offset: 1, color: 'rgba(25, 137, 250, 0.05)' }
            ]
          }
        }
      }
    ],
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      containLabel: true
    }
  }

  dailyChart.setOption(option)
}

// 渲染分类浏览量分布图
const renderCategoryChart = (data) => {
  if (!categoryChartRef.value) return

  if (!categoryChart) {
    categoryChart = echarts.init(categoryChartRef.value)
  }

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left',
      textStyle: {
        fontSize: 12
      }
    },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: true,
          formatter: '{b}\n{d}%'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          }
        },
        data: data.map(item => ({
          name: item.categoryName,
          value: item.totalViews
        }))
      }
    ]
  }

  categoryChart.setOption(option)
}

// 天数选择确认
const onDayConfirm = ({ selectedOptions }) => {
  selectedDays.value = selectedOptions[0].value
  fetchStatistics()
}

// 返回上一页
const goBack = () => {
  router.back()
}

// 跳转到新闻详情
const goToDetail = (id) => {
  router.push(`/news/detail/${id}`)
}

onMounted(() => {
  fetchStatistics()

  // 监听窗口大小变化，重新调整图表
  window.addEventListener('resize', () => {
    dailyChart?.resize()
    categoryChart?.resize()
  })
})
</script>

<style scoped>
.statistics {
  min-height: 100vh;
  background-color: #f7f8fa;
}

.content {
  padding-bottom: 20px;
}

.overview-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  padding: 10px;
}

.overview-cards :deep(.van-card) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  padding: 15px 10px;
}

.number {
  font-size: 24px;
  font-weight: bold;
  color: #fff;
}

.label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.9);
}

.chart-container {
  background: #fff;
  margin: 10px;
  padding: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.chart-title {
  font-size: 16px;
  font-weight: bold;
  margin: 0 0 15px;
  color: #323233;
}

.chart {
  width: 100%;
  height: 300px;
}

.hot-news-section {
  background: #fff;
  margin: 10px;
  padding: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.section-title {
  font-size: 16px;
  font-weight: bold;
  margin: 0 0 15px;
  color: #323233;
}

.rank-badge {
  display: inline-block;
  width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  border-radius: 50%;
  font-weight: bold;
  font-size: 12px;
  margin-right: 10px;
}

.rank-1 {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: #fff;
}

.rank-2 {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #fff;
}

.rank-3 {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  color: #fff;
}

.rank-4, .rank-5, .rank-6, .rank-7, .rank-8, .rank-9, .rank-10 {
  background: #f5f5f5;
  color: #999;
}
</style>

