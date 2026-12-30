/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#05050A',
          900: '#0A0B14',
          850: '#0F1120',
          800: '#15182B',
          700: '#1E223B',
        },
        neon: {
          purple: '#A855F7',
          violet: '#8B5CF6',
          blue: '#3B82F6',
          cyan: '#06B6D4',
          pink: '#EC4899',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['"Space Grotesk"', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        'glow-purple': '0 0 30px -5px rgba(168, 85, 247, 0.45)',
        'glow-blue': '0 0 30px -5px rgba(59, 130, 246, 0.45)',
        'glow-green': '0 0 35px -5px rgba(16, 185, 129, 0.5)',
        'glow-red': '0 0 35px -5px rgba(239, 68, 68, 0.5)',
        'card': '0 10px 40px -15px rgba(0, 0, 0, 0.65)',
      },
      backgroundImage: {
        'grid-subtle':
          'linear-gradient(to right, rgba(148, 163, 184, 0.04) 1px, transparent 1px), linear-gradient(to bottom, rgba(148, 163, 184, 0.04) 1px, transparent 1px)',
      },
      backgroundSize: {
        grid: '40px 40px',
      },
    },
  },
  plugins: [],
};
