import { Routes, Route } from 'react-router-dom'
import Layout from './components/ui/Layout'
import Dashboard from './pages/Dashboard'
import NewExperiment from './pages/NewExperiment'
import ExperimentDetail from './pages/ExperimentDetail'
import Compare from './pages/Compare'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/new" element={<NewExperiment />} />
        <Route path="/experiments/:id" element={<ExperimentDetail />} />
        <Route path="/compare" element={<Compare />} />
      </Routes>
    </Layout>
  )
}
