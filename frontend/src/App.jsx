import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import DocumentWorkspace from './layouts/DocumentWorkspace'
import ProtectedRoute from './routes/ProtectedRoute'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import MyDocuments from './pages/MyDocuments'
import UploadDocument from './pages/UploadDocument'
import DocumentDetails from './pages/DocumentDetails'
import DocumentAnalysis from './pages/DocumentAnalysis'
import ExtractedClauses from './pages/ExtractedClauses'
import DocumentLegal from './pages/DocumentLegal'
import LegalCorpus from './pages/LegalCorpus'
import DocumentSummary from './pages/DocumentSummary'
import CompareDocuments from './pages/CompareDocuments'
import IntelligentSearch from './pages/IntelligentSearch'
import AnalysisHistory from './pages/AnalysisHistory'
import Profile from './pages/Profile'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="documents" element={<MyDocuments />} />
          <Route path="documents/upload" element={<UploadDocument />} />
          <Route path="documents/:id" element={<DocumentWorkspace />}>
            <Route index element={<DocumentDetails />} />
            <Route path="analysis" element={<DocumentAnalysis />} />
            <Route path="clauses" element={<ExtractedClauses />} />
            <Route path="legal" element={<DocumentLegal />} />
            <Route path="summary" element={<DocumentSummary />} />
          </Route>
          <Route path="compare" element={<CompareDocuments />} />
          <Route path="compare/:cid" element={<CompareDocuments />} />
          <Route path="search" element={<IntelligentSearch />} />
          <Route path="legal" element={<LegalCorpus />} />
          <Route path="history" element={<AnalysisHistory />} />
          <Route path="profile" element={<Profile />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
