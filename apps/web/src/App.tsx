import { BrowserRouter, Route, Routes } from 'react-router'
import { Layout } from './components/Layout.tsx'
import { WeightsProvider } from './lib/weights.tsx'
import { CardPage } from './pages/CardPage.tsx'
import { Compare } from './pages/Compare.tsx'
import { Home } from './pages/Home.tsx'
import { Methodology } from './pages/Methodology.tsx'
import { NotFound } from './pages/NotFound.tsx'

export default function App() {
  return (
    <WeightsProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="p/:id" element={<CardPage />} />
            <Route path="comparar" element={<Compare />} />
            <Route path="metodologia" element={<Methodology />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </WeightsProvider>
  )
}
