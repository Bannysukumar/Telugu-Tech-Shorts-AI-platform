import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "./context/AuthContext";
import { AppLayout } from "./layouts/AppLayout";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { VideosPage } from "./pages/VideosPage";
import { GeneratePage } from "./pages/GeneratePage";
import { ProcessingPage } from "./pages/ProcessingPage";
import { ScheduledPage } from "./pages/ScheduledPage";
import { PublishedPage } from "./pages/PublishedPage";
import { FailedPage } from "./pages/FailedPage";
import { TopicsPage } from "./pages/TopicsPage";
import { CategoriesPage } from "./pages/CategoriesPage";
import { YouTubePage } from "./pages/YouTubePage";
import { AutomationPage } from "./pages/AutomationPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { PerformancePage } from "./pages/PerformancePage";
import { ActivityPage } from "./pages/ActivityPage";
import { SettingsPage } from "./pages/SettingsPage";
import { VideoDetailPage } from "./pages/VideoDetailPage";
import { GrowthOverviewPage } from "./pages/growth/GrowthOverviewPage";
import { TopicIntelligencePage } from "./pages/growth/TopicIntelligencePage";
import { CategoryIntelligencePage } from "./pages/growth/CategoryIntelligencePage";
import { ContentOptimizerPage } from "./pages/growth/ContentOptimizerPage";
import { PublishingOptimizerPage } from "./pages/growth/PublishingOptimizerPage";
import { LearningCenterPage } from "./pages/growth/LearningCenterPage";
import { AutomationControlsPage } from "./pages/growth/AutomationControlsPage";
import { RenderingDiagnosticsPage } from "./pages/RenderingDiagnosticsPage";

const client = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={client}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route path="/" element={<DashboardPage />} />
                <Route path="/videos" element={<VideosPage />} />
                <Route path="/videos/:id" element={<VideoDetailPage />} />
                <Route path="/generate" element={<GeneratePage />} />
                <Route path="/processing" element={<ProcessingPage />} />
                <Route path="/scheduled" element={<ScheduledPage />} />
                <Route path="/published" element={<PublishedPage />} />
                <Route path="/failed" element={<FailedPage />} />
                <Route path="/topics" element={<TopicsPage />} />
                <Route path="/categories" element={<CategoriesPage />} />
                <Route path="/youtube" element={<YouTubePage />} />
                <Route path="/automation" element={<AutomationPage />} />
                <Route path="/growth" element={<GrowthOverviewPage />} />
                <Route path="/growth/topics" element={<TopicIntelligencePage />} />
                <Route path="/growth/categories" element={<CategoryIntelligencePage />} />
                <Route path="/growth/content" element={<ContentOptimizerPage />} />
                <Route path="/growth/publishing" element={<PublishingOptimizerPage />} />
                <Route path="/growth/learning" element={<LearningCenterPage />} />
                <Route path="/growth/controls" element={<AutomationControlsPage />} />
                <Route path="/diagnostics/rendering" element={<RenderingDiagnosticsPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/performance" element={<PerformancePage />} />
                <Route path="/activity" element={<ActivityPage />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
        <Toaster theme="dark" position="top-right" />
      </AuthProvider>
    </QueryClientProvider>
  );
}
