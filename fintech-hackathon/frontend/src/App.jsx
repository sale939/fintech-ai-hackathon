import { Routes, Route, NavLink } from 'react-router-dom'
import CustomerPage from './CustomerPage'
import OfficerPage from './OfficerPage'
import RiskPage from './RiskPage'
import './App.css'

function TopNav() {
  return (
    <nav className="top-nav">
      <div className="nav-brand-group">
        <span className="nav-brand">AML Shield</span>
        <span className="nav-status-pill">
          <span className="nav-status-dot" />
          Live
        </span>
      </div>
      <div className="nav-tab-list">
        <NavLink to="/" end className={({ isActive }) => isActive ? 'nav-tab active' : 'nav-tab'}>
          Customer Payment
        </NavLink>
        <NavLink to="/officer" className={({ isActive }) => isActive ? 'nav-tab active' : 'nav-tab'}>
          Officer Review
        </NavLink>
        <NavLink to="/risk" className={({ isActive }) => isActive ? 'nav-tab active' : 'nav-tab'}>
          Risk Intelligence
        </NavLink>
      </div>
    </nav>
  )
}

export default function App() {
  return (
    <>
      <TopNav />
      <Routes>
        <Route path="/" element={<CustomerPage />} />
        <Route path="/officer" element={<OfficerPage />} />
        <Route path="/risk" element={<RiskPage />} />
      </Routes>
    </>
  )
}
