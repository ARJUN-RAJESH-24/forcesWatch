import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, ListChecks, Bell, User, Radio, Shield, BookOpen,
} from 'lucide-react'

const links = [
  { to: '/',            icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/entries',     icon: ListChecks,      label: 'Entries'   },
  { to: '/resources',   icon: BookOpen,        label: 'Resources' },
  { to: '/notifications', icon: Bell,          label: 'Alerts'    },
  { to: '/profile',     icon: User,            label: 'Profile'   },
  { to: '/sources',     icon: Radio,           label: 'Sources'   },
]

export function Navbar() {
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 h-16 bg-surface-card/80 backdrop-blur-md border-b border-surface-border flex items-center px-6 gap-8">
      {/* Logo */}
      <NavLink to="/" className="flex items-center gap-2.5 flex-shrink-0">
        <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
          <Shield className="w-4.5 h-4.5 text-white" size={18} />
        </div>
        <span className="font-bold text-white tracking-tight">ForcesWatch</span>
        <span className="badge bg-brand-950 text-brand-300 border border-brand-800 text-[10px] ml-1">
          v1
        </span>
      </NavLink>

      {/* Nav links */}
      <div className="flex items-center gap-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-brand-900/60 text-brand-300 border border-brand-800'
                  : 'text-slate-400 hover:text-white hover:bg-surface-hover'
              }`
            }
          >
            <Icon size={15} />
            {label}
          </NavLink>
        ))}
      </div>

      <div className="ml-auto flex items-center gap-2">
        <div className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse-slow" />
          Live monitoring active
        </div>
      </div>
    </nav>
  )
}
