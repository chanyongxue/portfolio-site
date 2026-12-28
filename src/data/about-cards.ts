// One trading card per fact on the About page. Placeholder copy for now: swap in the real facts later.
export interface AboutCard {
  no: string; // shown in the round badge, top left
  stat: string; // shown top right
  category: string; // the small line above the name
  title: string;
  subtitle: string;
  ability: string;
  flavor: string;
  hue: 'violet' | 'teal' | 'coral' | 'blue' | 'amber';
}

export const aboutCards: AboutCard[] = [
  {
    no: '1',
    stat: '★',
    category: 'Category · Origin',
    title: 'Card title',
    subtitle: 'Subtitle',
    ability: 'Ability text: one or two sentences with the fact about me that this card is for.',
    flavor: '“A short quote or aside goes here.”',
    hue: 'violet',
  },
  {
    no: '2',
    stat: '★',
    category: 'Category · Craft',
    title: 'Card title',
    subtitle: 'Subtitle',
    ability: 'Ability text: one or two sentences with the fact about me that this card is for.',
    flavor: '“A short quote or aside goes here.”',
    hue: 'teal',
  },
  {
    no: '3',
    stat: '★',
    category: 'Category · Wins',
    title: 'Card title',
    subtitle: 'Subtitle',
    ability: 'Ability text: one or two sentences with the fact about me that this card is for.',
    flavor: '“A short quote or aside goes here.”',
    hue: 'coral',
  },
  {
    no: '4',
    stat: '★',
    category: 'Category · Off the clock',
    title: 'Card title',
    subtitle: 'Subtitle',
    ability: 'Ability text: one or two sentences with the fact about me that this card is for.',
    flavor: '“A short quote or aside goes here.”',
    hue: 'blue',
  },
  {
    no: '5',
    stat: '★',
    category: 'Category · Say hi',
    title: 'Card title',
    subtitle: 'Subtitle',
    ability: 'Ability text: one or two sentences with the fact about me that this card is for.',
    flavor: '“A short quote or aside goes here.”',
    hue: 'amber',
  },
];
