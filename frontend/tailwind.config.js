/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        brand: {
          50:  '#f0f4ff',
          100: '#e0eaff',
          200: '#c2d4ff',
          300: '#93b4ff',
          400: '#5d8dff',
          500: '#3366ff',
          600: '#1a47f5',
          700: '#1335d6',
          800: '#152cac',
          900: '#162a88',
          950: '#111c54',
        },
        army:   { DEFAULT: '#16A34A', light: '#dcfce7' },
        navy:   { DEFAULT: '#2563EB', light: '#dbeafe' },
        iaf:    { DEFAULT: '#7C3AED', light: '#ede9fe' },
        capf:   { DEFAULT: '#B45309', light: '#fef3c7' },
        icg:    { DEFAULT: '#0891B2', light: '#cffafe' },
        ta:     { DEFAULT: '#65A30D', light: '#ecfccb' },
        surface: {
          DEFAULT: '#0f1117',
          card:    '#161b27',
          border:  '#1e2540',
          hover:   '#1c2235',
        },
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(12px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
