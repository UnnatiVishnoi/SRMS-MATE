<template>
  <v-card elevation="2" class="mb-4">
    <v-card-title class="text-h6 d-flex align-center flex-wrap" style="gap: 8px;">
      <v-icon class="mr-1">mdi-calendar-clock</v-icon>
      <span>Maintenances à venir</span>
      <v-chip v-if="overdueCount" size="small" color="error" variant="tonal">
        {{ overdueCount }} en retard
      </v-chip>
      <v-chip v-if="dueSoonCount" size="small" color="warning" variant="tonal">
        {{ dueSoonCount }} bientôt
      </v-chip>
    </v-card-title>
    <v-divider></v-divider>

    <v-card-text>
      <v-row v-if="loading" justify="center" class="py-4">
        <v-progress-circular indeterminate color="primary" />
      </v-row>

      <v-alert v-else-if="error" type="error" variant="tonal">
        Impossible de charger les maintenances à venir.
      </v-alert>

      <p v-else-if="!entries.length" class="text-caption text-grey text-center py-4">
        Aucune maintenance préventive planifiée.
      </p>

      <v-list v-else density="compact" class="py-0" style="max-height: 420px; overflow-y: auto;">
        <template v-for="(entry, index) in entries" :key="entry.id">
          <v-divider v-if="index > 0"></v-divider>
          <v-list-item
            :title="entry.equipementNom"
            :subtitle="entry.planNom"
            @click="openCounter(entry)"
          >
            <template v-slot:prepend>
              <v-icon :color="entry.status.color">{{ entry.status.icon }}</v-icon>
            </template>

            <template v-slot:append>
              <div class="text-right">
                <div class="font-weight-medium">{{ entry.datePrevue }}</div>
                <div class="text-caption text-grey">{{ entry.relativeLabel }}</div>
                <div v-if="entry.anticipationJours" class="text-caption text-grey">
                  Déclenchement : {{ entry.dateDeclenchement }} ({{ entry.anticipationJours }} j avant)
                </div>
                <v-chip size="x-small" :color="entry.status.color" variant="tonal" class="mt-1">
                  {{ entry.status.label }}
                </v-chip>
              </div>
            </template>
          </v-list-item>
        </template>
      </v-list>
    </v-card-text>
  </v-card>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useApi } from '@/composables/useApi';
import { API_BASE_URL } from '@/utils/constants';
import { formatCalendarDate } from '@/utils/helpers';

const DUE_SOON_DAYS = 7;
const ORDINAL_EPOCH = 719162; // 1970-01-01 en nombre de jours depuis 01/01/0001 (base 0)

const api = useApi(API_BASE_URL);
const router = useRouter();

const loading = ref(false);
const error = ref(null);
const items = ref([]);

// Nombre de jours écoulés depuis 01/01/0001 jusqu'à aujourd'hui (UTC), base 0
const todayOrdinal = () => {
  const now = new Date();
  const todayUtc = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  return Math.floor(todayUtc / 86400000) - ORDINAL_EPOCH;
};

const getStatus = (daysUntil) => {
  if (daysUntil < 0) {
    return { key: 'overdue', label: 'En retard', color: 'error', icon: 'mdi-alert-circle' };
  }
  if (daysUntil <= DUE_SOON_DAYS) {
    return { key: 'dueSoon', label: 'Bientôt due', color: 'warning', icon: 'mdi-clock-alert' };
  }
  return { key: 'upcoming', label: 'Planifiée', color: 'info', icon: 'mdi-calendar-check' };
};

const getRelativeLabel = (daysUntil) => {
  if (daysUntil < 0) return `Retard de ${Math.abs(daysUntil)} j`;
  if (daysUntil === 0) return "Aujourd'hui";
  return `Dans ${daysUntil} j`;
};

const entries = computed(() => {
  const today = todayOrdinal();

  return items.value
    .map((item) => {
      const prochaine = Number(item.prochaineMaintenance);
      if (!Number.isFinite(prochaine)) return null;

      const anticipation = Number(item.anticipationJours) || 0;
      const declenchement = Number.isFinite(Number(item.dateDeclenchement))
        ? Number(item.dateDeclenchement)
        : prochaine - anticipation;
      const daysUntil = Math.round(declenchement - today);

      return {
        id: item.id,
        equipementNom: item.equipement?.nom || 'Équipement inconnu',
        planNom: item.planMaintenance?.nom || 'Maintenance préventive',
        compteurId: item.compteur?.id ?? null,
        datePrevue: formatCalendarDate(prochaine),
        dateDeclenchement: formatCalendarDate(declenchement),
        anticipationJours: anticipation,
        daysUntil,
        relativeLabel: getRelativeLabel(daysUntil),
        status: getStatus(daysUntil),
      };
    })
    .filter(Boolean)
    .sort((a, b) => a.daysUntil - b.daysUntil);
});

const overdueCount = computed(() => entries.value.filter((e) => e.status.key === 'overdue').length);
const dueSoonCount = computed(() => entries.value.filter((e) => e.status.key === 'dueSoon').length);

const openCounter = (entry) => {
  if (entry.compteurId) {
    router.push({ name: 'CounterDetail', params: { id: entry.compteurId } });
  }
};

const fetchUpcoming = async () => {
  loading.value = true;
  error.value = null;
  try {
    const response = await api.get('maintenance/');
    items.value = Array.isArray(response) ? response : [];
  } catch (err) {
    error.value = err;
    console.error(err);
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  fetchUpcoming();
});
</script>
