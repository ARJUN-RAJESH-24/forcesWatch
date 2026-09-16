import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Navbar } from './components/Navbar'
import { Dashboard } from './pages/Dashboard'
import { Entries } from './pages/Entries'
import { Notifications } from './pages/Notifications'
import { Profile } from './pages/Profile'
import { Sources } from './pages/Sources'
import { Resources } from './pages/Resources'

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen">
        <Navbar />
        <main className="pt-24 pb-12 px-4 sm:px-6 max-w-6xl mx-auto">
          <Routes>
            <Route path="/"               element={<Dashboard />}     />
            <Route path="/entries"        element={<Entries />}       />
            <Route path="/resources"      element={<Resources />}     />
            <Route path="/notifications"  element={<Notifications />} />
            <Route path="/profile"        element={<Profile />}       />
            <Route path="/sources"        element={<Sources />}       />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
