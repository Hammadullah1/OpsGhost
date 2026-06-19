import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Landing from "./pages/Landing";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import IncidentReport from "./pages/IncidentReport";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/dashboard/:businessId" element={<Dashboard />} />
        <Route path="/report/:reportId" element={<IncidentReport />} />
        <Route path="/dashboard/:businessId/report/:reportId" element={<IncidentReport />} />
      </Routes>
    </BrowserRouter>
  );
}
