/** Static data loader and UI localization helpers for StoryKids */

const storyCache = new Map();

export async function loadCatalog() {
  const res = await fetch("data/catalog.json");
  if (!res.ok) throw new Error(`Failed to load catalog (${res.status})`);
  return res.json();
}

export async function loadStory(slug) {
  if (storyCache.has(slug)) return storyCache.get(slug);
  const res = await fetch(`data/stories/${slug}.json`);
  if (!res.ok) throw new Error(`Failed to load story '${slug}' (${res.status})`);
  const data = await res.json();
  storyCache.set(slug, data);
  return data;
}

export const UI_STRINGS = {
  en: {
    tagline: "Tap, listen & read together",
    shelfTitle: "Picture Books",
    storiesCount: (n) => `${n} ${n === 1 ? "Story" : "Stories"}`,
    scenesCount: (n) => `${n} scenes`,
    ages: (a) => `Ages ${a}`,
    readListen: "Read & Listen",
    sceneOf: (i, n) => `Scene ${i} of ${n}`,
    tapHint: "Tap any word to hear it again",
    greatJob: "Great Job Reading!",
    storyMoral: "Story Moral",
    wordExplorer: "Tap a Word to Practice!",
    tryAnotherLang: "Try reading in another language:",
    readAgain: "Read Again",
    moreStories: "More Stories",
    autoLabel: "Auto",
  },
  hi: {
    tagline: "सुनें, पढ़ें और शब्दों पर टैप करें",
    shelfTitle: "चित्र कहानियाँ",
    storiesCount: (n) => `${n} कहानी`,
    scenesCount: (n) => `${n} दृश्य`,
    ages: (a) => `उम्र ${a}`,
    readListen: "पढ़ें और सुनें",
    sceneOf: (i, n) => `दृश्य ${i} / ${n}`,
    tapHint: "दोबारा सुनने के लिए किसी भी शब्द पर टैप करें",
    greatJob: "शाबाश! कहानी पूरी हुई!",
    storyMoral: "कहानी की सीख",
    wordExplorer: "अभ्यास के लिए किसी शब्द पर टैप करें!",
    tryAnotherLang: "दूसरी भाषा में भी पढ़ें:",
    readAgain: "फिर से पढ़ें",
    moreStories: "और कहानियाँ",
    autoLabel: "ऑटो",
  },
  es: {
    tagline: "Toca, escucha y lee juntos",
    shelfTitle: "Cuentos Ilustrados",
    storiesCount: (n) => `${n} ${n === 1 ? "Cuento" : "Cuentos"}`,
    scenesCount: (n) => `${n} escenas`,
    ages: (a) => `Edades ${a}`,
    readListen: "Leer y Escuchar",
    sceneOf: (i, n) => `Escena ${i} de ${n}`,
    tapHint: "Toca cualquier palabra para escucharla de nuevo",
    greatJob: "¡Excelente Lectura!",
    storyMoral: "Moraleja",
    wordExplorer: "¡Toca una palabra para practicar!",
    tryAnotherLang: "Prueba leer en otro idioma:",
    readAgain: "Leer Otra Vez",
    moreStories: "Más Cuentos",
    autoLabel: "Auto",
  },
};

export function tUI(lang) {
  return UI_STRINGS[lang] || UI_STRINGS.en;
}
