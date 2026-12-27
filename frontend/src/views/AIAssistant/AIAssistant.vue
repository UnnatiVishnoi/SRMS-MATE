<template>
  <v-container fluid style="max-width: 1000px">
    <v-card elevation="2">
      <v-card-title class="d-flex align-center flex-wrap" style="gap: 8px;">
        <v-icon color="primary" class="mr-1">mdi-robot-outline</v-icon>
        <span class="text-h6">Assistant IA — Maintenance hospitalière</span>
        <v-spacer />
        <v-btn
          size="small"
          variant="tonal"
          prepend-icon="mdi-broom"
          :disabled="!messages.length || loading"
          @click="clearConversation"
        >
          Effacer
        </v-btn>
      </v-card-title>
      <v-card-subtitle class="pb-3">
        Réponses en lecture seule, basées uniquement sur les données auxquelles votre compte a accès.
        Aucune modification n'est effectuée dans la base.
      </v-card-subtitle>
      <v-divider />

      <v-alert
        v-if="error"
        type="error"
        variant="tonal"
        closable
        class="mx-4 mt-4"
        @click:close="error = ''"
      >
        {{ error }}
      </v-alert>

      <div ref="scrollArea" class="chat-scroll pa-4">
        <div v-if="!messages.length" class="text-center text-medium-emphasis py-8">
          <v-icon size="48" color="primary">mdi-robot-outline</v-icon>
          <div class="text-subtitle-1 mt-3">
            Posez une question sur l'état des équipements et la maintenance.
          </div>
          <div class="text-caption mt-1">
            Les réponses factuelles proviennent de votre base GIMAO ; les conseils généraux sont signalés séparément.
          </div>
        </div>

        <div
          v-for="(msg, index) in messages"
          :key="index"
          class="mb-4 d-flex"
          :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
        >
          <v-card
            :color="msg.role === 'user' ? 'primary' : undefined"
            :variant="msg.role === 'user' ? 'flat' : 'tonal'"
            max-width="85%"
            class="pa-3"
          >
            <div
              class="d-flex align-center mb-1 text-caption"
              :class="msg.role === 'user' ? 'text-white' : 'text-medium-emphasis'"
            >
              <v-icon size="16" class="mr-1">
                {{ msg.role === 'user' ? 'mdi-account' : 'mdi-robot' }}
              </v-icon>
              {{ msg.role === 'user' ? 'Vous' : 'Assistant IA' }}
            </div>

            <div v-if="msg.role === 'user'" class="text-body-2" style="white-space: pre-wrap;">
              {{ msg.content }}
            </div>

            <template v-else>
              <v-chip
                size="x-small"
                color="success"
                variant="tonal"
                class="mb-2"
                prepend-icon="mdi-database-lock"
              >
                Faits issus de la base de données autorisée
              </v-chip>
              <div class="text-body-2" style="white-space: pre-wrap;">{{ msg.facts }}</div>

              <template v-if="msg.guidance">
                <v-divider class="my-3" />
                <v-chip
                  size="x-small"
                  color="info"
                  variant="tonal"
                  class="mb-2"
                  prepend-icon="mdi-lightbulb-outline"
                >
                  Conseils généraux (hors base de données)
                </v-chip>
                <div class="text-body-2 text-medium-emphasis" style="white-space: pre-wrap;">
                  {{ msg.guidance }}
                </div>
              </template>
            </template>
          </v-card>
        </div>

        <div v-if="loading" class="d-flex align-center text-medium-emphasis py-2">
          <v-progress-circular indeterminate size="20" color="primary" class="mr-2" />
          L'assistant analyse les données autorisées…
        </div>
      </div>

      <v-divider />

      <v-card-text class="pb-2">
        <div class="text-caption text-medium-emphasis mb-2">Questions suggérées</div>
        <div class="d-flex flex-wrap" style="gap: 8px;">
          <v-chip
            v-for="question in suggestedQuestions"
            :key="question"
            size="small"
            variant="outlined"
            color="primary"
            :disabled="loading"
            @click="sendQuestion(question)"
          >
            {{ question }}
          </v-chip>
        </div>
      </v-card-text>

      <v-card-text class="pt-0">
        <v-row dense align="end">
          <v-col cols="12" sm="10">
            <v-textarea
              v-model="draft"
              label="Votre question"
              placeholder="Ex. : Quels équipements nécessitent une maintenance bientôt ?"
              rows="2"
              auto-grow
              density="compact"
              variant="outlined"
              counter
              :maxlength="1000"
              :disabled="loading"
              @keydown.enter.exact.prevent="sendDraft"
            />
          </v-col>
          <v-col cols="12" sm="2">
            <v-btn
              color="primary"
              block
              :loading="loading"
              :disabled="!canSend"
              prepend-icon="mdi-send"
              @click="sendDraft"
            >
              Envoyer
            </v-btn>
          </v-col>
        </v-row>
      </v-card-text>
    </v-card>
  </v-container>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue';
import { useApi } from '@/composables/useApi';

const api = useApi();

const MAX_MESSAGE_LENGTH = 1000;
const suggestedQuestions = [
  'Which equipment needs maintenance soon?',
  'Show overdue maintenance.',
  'What is the maintenance history of equipment X?',
  'Which machines have the most service requests?',
];

const draft = ref('');
const messages = ref([]);
const loading = ref(false);
const error = ref('');
const scrollArea = ref(null);

const canSend = computed(() => draft.value.trim().length > 0 && !loading.value);

/**
 * Sépare les faits vérifiés en base des conseils généraux produits par le modèle.
 */
const parseAnswer = (text) => {
  const raw = text || '';
  const guidanceMatch = raw.match(/(?:^|\n)#{0,3}\s*Conseils généraux\s*:?\s*(?:\n|$)/i);
  if (!guidanceMatch) {
    return {
      facts: raw.replace(/^#{0,3}\s*Faits issus de la base\s*:?\s*\n?/i, '').trim(),
      guidance: '',
    };
  }
  const factsPart = raw.slice(0, guidanceMatch.index);
  const guidancePart = raw.slice(guidanceMatch.index + guidanceMatch[0].length);
  return {
    facts: factsPart.replace(/^#{0,3}\s*Faits issus de la base\s*:?\s*\n?/i, '').trim(),
    guidance: guidancePart.trim(),
  };
};

const scrollToBottom = async () => {
  await nextTick();
  if (scrollArea.value) {
    scrollArea.value.scrollTop = scrollArea.value.scrollHeight;
  }
};

const sendQuestion = async (question) => {
  const text = (question || '').trim();
  if (!text || loading.value || text.length > MAX_MESSAGE_LENGTH) return;

  error.value = '';
  const history = messages.value.slice(-10).map(({ role, content }) => ({ role, content }));
  messages.value.push({ role: 'user', content: text });
  loading.value = true;
  await scrollToBottom();

  try {
    const response = await api.post('chatbot/', { message: text, history });
    const { facts, guidance } = parseAnswer(response?.answer);
    messages.value.push({ role: 'assistant', content: response?.answer || '', facts, guidance });
  } catch (err) {
    error.value = err?.response?.data?.error || err?.message || "Erreur lors de l'appel à l'assistant IA.";
  } finally {
    loading.value = false;
    await scrollToBottom();
  }
};

const sendDraft = () => {
  const text = draft.value.trim();
  if (!text) return;
  draft.value = '';
  sendQuestion(text);
};

const clearConversation = () => {
  messages.value = [];
  error.value = '';
  draft.value = '';
};
</script>

<style scoped>
.chat-scroll {
  max-height: 55vh;
  overflow-y: auto;
}
</style>
