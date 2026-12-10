import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'zod';

const englishParagraph = z.object({
  pid: z.string(),
  type: z.enum(['h', 'p', 'li', 'table']),
  text: z.string(),
});

const lettersEn = defineCollection({
  loader: glob({ pattern: '*.json', base: './content/letters/en' }),
  schema: z.object({
    id: z.string(),
    author: z.string(),
    series: z.string(),
    year: z.number().int(),
    title: z.string(),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
    sourceUrl: z.url(),
    paragraphs: z.array(englishParagraph).min(1),
  }),
});

const lettersZh = defineCollection({
  loader: glob({ pattern: '*.json', base: './content/letters/zh' }),
  schema: z.object({
    id: z.string(),
    title: z.string(),
    paragraphs: z.array(z.object({
      pid: z.string(),
      text: z.string(),
      src: z.enum(['model', 'youdao', 'human']).optional(),
    })).min(1),
  }),
});

export const collections = { lettersEn, lettersZh };
