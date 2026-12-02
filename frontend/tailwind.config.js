/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        brand: { 50:'#f0f4ff', 500:'#4f6ef7', 700:'#3451d1', 900:'#1a2a8f' },
        tier: {
          easy:     '#22c55e',
          moderate: '#f59e0b',
          hard:     '#f97316',
          critical: '#ef4444',
        }
      }
    }
  },
  plugins: []
}
