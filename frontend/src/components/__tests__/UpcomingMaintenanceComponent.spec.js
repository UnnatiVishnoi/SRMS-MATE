import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { createVuetify } from 'vuetify';
import * as components from 'vuetify/components';
import * as directives from 'vuetify/directives';
import UpcomingMaintenanceComponent from '../UpcomingMaintenanceComponent.vue';

const mockRouter = { push: vi.fn() };
const mockGet = vi.fn();

vi.mock('vue-router', () => ({
  useRouter: () => mockRouter,
}));

vi.mock('@/composables/useApi', () => ({
  useApi: () => ({ get: mockGet }),
}));

const vuetify = createVuetify({ components, directives });

const todayOrdinal = () => {
  const now = new Date();
  return Math.floor(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) / 86400000) - 719162;
};

const makeItem = (id, designation, prochaineMaintenance, anticipationJours = null) => ({
  id,
  prochaineMaintenance,
  anticipationJours,
  dateDeclenchement: prochaineMaintenance - (anticipationJours || 0),
  compteur: { id },
  planMaintenance: { id, nom: `Plan ${id}` },
  equipement: { id, nom: designation },
});

describe('UpcomingMaintenanceComponent.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('affiche les équipements avec les états en retard, bientôt due et planifiée', async () => {
    const today = todayOrdinal();
    mockGet.mockResolvedValue([
      makeItem(1, 'Pompe A', today + 30),
      makeItem(2, 'Compresseur B', today - 2),
      makeItem(3, 'Moteur C', today + 3),
    ]);

    const wrapper = mount(UpcomingMaintenanceComponent, {
      global: { plugins: [vuetify] },
    });
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain('Pompe A');
    expect(text).toContain('Compresseur B');
    expect(text).toContain('Moteur C');
    expect(text).toContain('En retard');
    expect(text).toContain('Bientôt due');
    expect(text).toContain('Planifiée');
    expect(mockGet).toHaveBeenCalledWith('maintenance/');
  });

  it('tient compte de anticipationJours pour le déclenchement', async () => {
    const today = todayOrdinal();
    mockGet.mockResolvedValue([
      makeItem(1, 'Équipement anticipé', today + 10, 10),
    ]);

    const wrapper = mount(UpcomingMaintenanceComponent, {
      global: { plugins: [vuetify] },
    });
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain('Équipement anticipé');
    expect(text).toContain('Déclenchement :');
    expect(text).toContain('(10 j avant)');
    expect(text).toContain("Aujourd'hui");
    expect(text).toContain('Bientôt due');
  });

  it('affiche un état vide quand aucune maintenance n’est renvoyée', async () => {
    mockGet.mockResolvedValue([]);

    const wrapper = mount(UpcomingMaintenanceComponent, {
      global: { plugins: [vuetify] },
    });
    await flushPromises();

    expect(wrapper.text()).toContain('Aucune maintenance préventive planifiée.');
  });
});
