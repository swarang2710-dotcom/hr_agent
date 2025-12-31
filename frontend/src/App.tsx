import { Routes, Route } from 'react-router-dom'
import PortalSelector from './portals/PortalSelector'
import HRPortal from './portals/HRPortal'
import CandidatePortal from './portals/CandidatePortal'

function App() {
  return (
    <Routes>
      {/* Portal Selector (Home) */}
      <Route path="/" element={<PortalSelector />} />
      
      {/* HR Portal - Full Access to all features */}
      <Route path="/hr/*" element={<HRPortal />} />
      
      {/* Candidate Portal - FAQ Chatbot Only */}
      <Route path="/candidate" element={<CandidatePortal />} />
    </Routes>
  )
}

export default App
