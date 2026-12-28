import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createVuetify } from 'vuetify';
import * as components from 'vuetify/components';
import * as directives from 'vuetify/directives';
import AIAssistant from '../AIAssistant.vue';

const mockPost = vi.fn();

vi.mock('@/composables/useApi', () => ({
  useApi: () => ({ post: mockPost }),
}));

const vuetify = createVuetify({ components, directives });

const createWrapper = () => mount(AIAssistant, {
  global: { plugins: [vuetify] },
});

describe('AIAssistant.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('affiche les quatre questions suggérées et envoie une question', async () => {
    mockPost.mockResolvedValue({
      answer: 'Faits issus de la base\n- Pompe A\n\nConseils généraux\n- Vérifier les joints',
      model: 'gemini-3.5-flash-lite',
    });

    const wrapper = createWrapper();
    const chips = wrapper.findAll('.v-chip');
    const texts = chips.map((c) => c.text());

    expect(texts).toContain('Which equipment needs maintenance soon?');
    expect(texts).toContain('Show overdue maintenance.');
    expect(texts).toContain('What is the maintenance history of equipment X?');
    expect(texts).toContain('Which machines have the most service requests?');

    const suggested = chips.find((c) => c.text() === 'Show overdue maintenance.');
    await suggested.trigger('click');
    await flushPromises();

    expect(mockPost).toHaveBeenCalledWith('chatbot/', {
      message: 'Show overdue maintenance.',
      history: [],
    });
    const text = wrapper.text();
    expect(text).toContain('Pompe A');
    expect(text).toContain('Facts from the authorized database');
    expect(text).toContain('General guidance (outside the database)');
    expect(text).toContain('Vérifier les joints');
  });

  it('conserve l’historique de la session et l’envoie avec la question suivante', async () => {
    mockPost
      .mockResolvedValueOnce({ answer: 'Faits issus de la base\n- Réponse 1' })
      .mockResolvedValueOnce({ answer: 'Faits issus de la base\n- Réponse 2' });

    const wrapper = createWrapper();
    const chips = wrapper.findAll('.v-chip');
    await chips.find((c) => c.text() === 'Which equipment needs maintenance soon?').trigger('click');
    await flushPromises();
    await chips.find((c) => c.text() === 'Which machines have the most service requests?').trigger('click');
    await flushPromises();

    expect(mockPost).toHaveBeenNthCalledWith(2, 'chatbot/', {
      message: 'Which machines have the most service requests?',
      history: [
        { role: 'user', content: 'Which equipment needs maintenance soon?' },
        { role: 'assistant', content: 'Faits issus de la base\n- Réponse 1' },
      ],
    });
    expect(wrapper.text()).toContain('Réponse 2');
  });

  it('affiche un indicateur de chargement puis une erreur de configuration', async () => {
    let rejectPromise;
    mockPost.mockReturnValue(new Promise((_, reject) => { rejectPromise = reject; }));

    const wrapper = createWrapper();
    const chips = wrapper.findAll('.v-chip');
    await chips.find((c) => c.text() === 'Show overdue maintenance.').trigger('click');

    expect(wrapper.text()).toContain('The assistant is analyzing the authorized data…');

    rejectPromise({
      response: { data: { error: "GEMINI_API_KEY n'est pas configurée sur le serveur." } },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("GEMINI_API_KEY n'est pas configurée sur le serveur.");
  });

  it('permet d’effacer la conversation de la session', async () => {
    mockPost.mockResolvedValue({ answer: 'Faits issus de la base\n- Pompe A' });
    const wrapper = createWrapper();
    const chips = wrapper.findAll('.v-chip');
    await chips.find((c) => c.text() === 'Show overdue maintenance.').trigger('click');
    await flushPromises();

    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Clear'));
    await clearBtn.trigger('click');
    await flushPromises();

    expect(wrapper.text()).toContain('Ask a question about equipment status and maintenance.');
    expect(wrapper.text()).not.toContain('Pompe A');
  });
});
