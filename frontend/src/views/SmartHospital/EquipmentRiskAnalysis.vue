<template>
  <v-container fluid class="sh-page pa-0">
    <div class="sh-page-header">
      <div>
        <div class="sh-eyebrow">Predictive Analysis · Equipment Risk</div>
        <h1 class="sh-title">{{ current?.designation || 'Equipment Risk' }}</h1>
        <p class="sh-subtitle">
          {{ current?.reference || '' }} · Model {{ modelVersion }} · Assessed
          {{ formatDate(current?.generated_at) }}
        </p>
      </div>
      <div class="d-flex gap-2 flex-wrap">
        <v-btn variant="outlined" :to="{ name: 'PredictiveMaintenance' }">All Analytics</v-btn>
        <v-btn v-if="current?.profile_url" color="primary" :to="current.profile_url">Equipment Profile</v-btn>
      </div>
    </div>

    <v-alert v-if="error" type="error" variant="tonal" class="mb-4">{{ error }}</v-alert>
    <div v-if="loading" class="sh-skeleton" style="height: 240px;" />

    <template v-else-if="current">
      <v-row dense class="mb-4">
        <v-col cols="12" md="4">
          <v-card class="sh-stat pa-5 h-100">
            <div class="sh-stat-label">Current Risk</div>
            <div class="text-h3 font-weight-bold mt-2 sh-numeric" :style="{ color: riskColor(current.risk_level) }">
              {{ current.risk_score !== null ? current.risk_score : '—' }}
              <span class="text-body-1 text-medium-emphasis">/100</span>
            </div>
            <div class="mt-2">
              <span class="sh-badge" :class="riskBadge(current.risk_level)">{{ current.risk_category }}</span>
            </div>
          </v-card>
        </v-col>
        <v-col cols="12" md="4">
          <v-card class="sh-stat pa-5 h-100">
            <div class="sh-stat-label">Data Confidence</div>
            <div class="text-h4 font-weight-bold mt-3">
              {{ current.confidence?.level || 'low' }}
              <span class="text-body-2 text-medium-emphasis">({{ Math.round((current.confidence?.score || 0) * 100) }}%)</span>
            </div>
            <div class="sh-stat-foot">Data sufficiency indicator — not validated prediction accuracy.</div>
          </v-card>
        </v-col>
        <v-col cols="12" md="4">
          <v-card class="sh-stat pa-5 h-100">
            <div class="sh-stat-label">Operational Metrics</div>
            <div class="d-flex flex-wrap gap-4 mt-3 text-body-2">
              <span><strong>{{ current.failure_count }}</strong> failures</span>
              <span><strong>{{ current.work_order_count }}</strong> work orders</span>
              <span><strong>{{ current.downtime_hours ?? '—' }}</strong> downtime h</span>
              <span><strong>{{ current.mean_time_between_failures_days ?? '—' }}</strong> MTBF d</span>
            </div>
            <div class="sh-stat-foot">Recorded history over {{ current.window_days }} days</div>
          </v-card>
        </v-col>
      </v-row>

      <v-row dense class="mb-4">
        <v-col cols="12" md="6">
          <v-card class="pa-4 h-100">
            <div class="sh-section-title mb-3">Risk Contributing Factors</div>
            <div v-for="f in (current.contributing_factors || [])" :key="f.factor" class="mb-3">
              <div class="d-flex justify-space-between text-body-2 font-weight-medium">
                <span>{{ f.factor }}</span>
                <span class="sh-numeric">{{ f.points }}/{{ f.max_points }} pts</span>
              </div>
              <v-progress-linear :model-value="(f.points / f.max_points) * 100" height="6"
                :color="riskColor(current.risk_level)" rounded class="my-1" />
              <div class="text-caption text-medium-emphasis">{{ f.detail }}</div>
            </div>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card class="pa-4 h-100">
            <div class="d-flex align-center justify-space-between mb-3">
              <span class="sh-section-title">Recommended Preventive Actions</span>
            </div>
            <v-list v-if="(current.recommendations || []).length" density="compact" class="pa-0">
              <v-list-item v-for="rec in current.recommendations" :key="rec">
                <template #prepend><v-icon icon="mdi-lightbulb-outline" color="primary" size="18" class="mr-3" /></template>
                <v-list-item-title class="text-body-2">{{ rec }}</v-list-item-title>
              </v-list-item>
            </v-list>
            <div v-else class="text-body-2 text-medium-emphasis">No recommendations.</div>

            <div v-if="canAct" class="d-flex flex-wrap gap-2 mt-4">
              <v-btn size="small" color="primary" variant="tonal" prepend-icon="mdi-calendar-plus"
                :loading="applying" @click="apply('create_preventive_plan')">
                Create Preventive Plan
              </v-btn>
              <v-btn size="small" variant="outlined" prepend-icon="mdi-file-document-plus"
                :loading="applying" @click="apply('create_inspection_request')">
                Create Inspection Request
              </v-btn>
            </div>
            <div class="text-caption text-medium-emphasis mt-2">
              Recommendations are never applied automatically; an authorized user must trigger creation.
            </div>
            <v-alert v-if="applyError" type="error" density="compact" class="mt-2">{{ applyError }}</v-alert>
          </v-card>
        </v-col>
      </v-row>

      <v-row dense>
        <v-col cols="12" md="6">
          <v-card class="pa-4">
            <div class="sh-section-title mb-2">Breakdown History</div>
            <v-list v-if="breakdowns.length" density="compact" class="pa-0">
              <v-list-item v-for="d in breakdowns" :key="d.id" :to="`/Failure/${d.id}`">
                <template #prepend><v-icon icon="mdi-alert-circle-outline" color="warning" size="18" class="mr-3" /></template>
                <v-list-item-title class="text-body-2">DI-{{ String(d.id).padStart(4, '0') }} — {{ d.name }}</v-list-item-title>
                <v-list-item-subtitle>{{ d.status }} · {{ formatDate(d.date) }}</v-list-item-subtitle>
              </v-list-item>
            </v-list>
            <div v-else class="text-body-2 text-medium-emphasis">No recorded breakdowns.</div>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card class="pa-4">
            <div class="sh-section-title mb-2">Previous Risk Assessments</div>
            <v-data-table :headers="historyHeaders" :items="previous" :items-per-page="8"
              hide-default-footer no-data-text="No earlier assessments.">
              <template #item.risk_score="{ item }">
                <span class="sh-badge" :class="riskBadge(item.risk_level)">
                  {{ item.risk_score !== null ? item.risk_score : '—' }} · {{ item.risk_level }}
                </span>
              </template>
              <template #item.generated_at="{ item }">{{ formatDate(item.generated_at) }}</template>
            </v-data-table>
          </v-card>
        </v-col>
      </v-row>
    </template>

    <div v-else class="sh-empty py-12">
      <div class="sh-empty-icon"><v-icon icon="mdi-chart-box-outline" size="24" /></div>
      <div class="text-body-2">No predictive assessment exists for this equipment yet. Run an analysis first.</div>
    </div>

    <v-snackbar v-model="snackbar" :color="snackbarColor" timeout="4000">{{ snackbarMessage }}</v-snackbar>
  </v-container>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useStore } from 'vuex'
import { useApi } from '@/composables/useApi'
import { API_BASE_URL } from '@/utils/constants'

const route = useRoute()
const router = useRouter()
const store = useStore()
const api = useApi(API_BASE_URL)

const loading = ref(true)
const error = ref('')
const current = ref(null)
const previous = ref([])
const breakdowns = ref([])
const modelVersion = ref('')
const applying = ref(false)
const applyError = ref('')
const snackbar = ref(false)
const snackbarColor = ref('success')
const snackbarMessage = ref('')
const canAct = computed(() => store.getters.hasPermission('mp:create') || store.getters.hasPermission('di:create'))

const historyHeaders = [
  { title: 'Date', value: 'generated_at' },
  { title: 'Risk', value: 'risk_score' },
  { title: 'Model', value: 'model_version' },
]
const formatDate = (s) => (s ? new Date(s).toLocaleString('en-US', { dateStyle: 'medium', timeStyle: 'short' }) : '—')
const riskColor = (level) => ({ Critical: 'var(--sh-danger)', High: '#f97316', Medium: 'var(--sh-warning)', Low: 'var(--sh-success)' }[level] || 'var(--sh-text-subtle)')
const riskBadge = (level) => ({ Critical: 'danger', High: 'danger', Medium: 'warning', Low: 'success' }[level] || 'neutral')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.get('smart-hospital/predictions/equipment-detail/', {
      equipment_id: route.params.id,
    })
    current.value = res.current
    previous.value = res.previous_assessments || []
    breakdowns.value = res.breakdown_history || []
    modelVersion.value = res.model_version
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Unable to load risk analysis.'
  } finally {
    loading.value = false
  }
}

async function apply(action) {
  applying.value = true
  applyError.value = ''
  try {
    const res = await api.post('smart-hospital/predictions/apply-recommendation/', {
      snapshot_id: current.value.id, action,
    })
    snackbarColor.value = 'success'
    snackbarMessage.value = res.message
    snackbar.value = true
  } catch (err) {
    applyError.value = err?.response?.data?.detail || 'Unable to create record.'
  } finally {
    applying.value = false
  }
}

onMounted(load)
</script>
