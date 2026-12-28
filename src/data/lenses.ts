export type LensId = 'ai' | 'consumer' | 'enterprise';

export interface Lens {
  id: LensId;
  label: string;
  path: string;
  description: string;
}

/** Audience lenses. Each one gets its own page at /for/<id>/ that you can link from an application. */
export const lenses: Lens[] = [
  {
    id: 'ai',
    label: 'AI products',
    path: '/for/ai/',
    description: 'AI product design work by Courtney Chan.',
  },
  {
    id: 'consumer',
    label: 'Consumer & mobile',
    path: '/for/consumer/',
    description: 'Consumer and mobile product design work by Courtney Chan.',
  },
  {
    id: 'enterprise',
    label: 'Enterprise B2B',
    path: '/for/enterprise/',
    description: 'Enterprise B2B product design work by Courtney Chan.',
  },
];

export const site = {
  name: 'Courtney Chan',
  headline: 'Raising the <span data-land>bar</span> for regulated product experiences.',
  // Two short paragraphs under the headline: work, then life outside it. On load the asterisk bounces on each .hit phrase.
  bio: [
    "I'm a <span class='hit'>Senior Product Designer</span> and a <span class='hit'>self-starter</span> who takes problems from rough idea to shipped product, and I do my best work alongside others, finding the solution together. My own pursuit of knowledge has taken me from a <span class='hit'>BFA in Graphic Design</span> to an <span class='hit'>MS in Human-Computer Interaction</span> and a <span class='hit'>graduate certificate in Applied AI and Machine Learning</span>, and I love extending what I've learned to others through workshops and mentorship.",
    "Outside of work, you'll find me rock climbing, indoors and out, gaming on my PC, or making traditional art in graphite and acrylics.",
  ],
  description:
    'Courtney Chan is a Senior Product Designer at Knowledge Coop, designing user-centric and data-driven solutions.',
  email: 'courtneychan.design@gmail.com',
  links: [
    { label: 'LinkedIn', href: 'https://www.linkedin.com/in/chanyongxue/' },
    { label: 'GitHub', href: 'https://github.com/chanyongxue/' },
    { label: 'DevPost', href: 'https://devpost.com/courtneychan-design' },
  ],
};
