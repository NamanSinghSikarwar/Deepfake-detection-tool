import { createBrowserRouter } from "react-router";
import { Layout } from "./components/Layout";
import { Home } from "./routes/Home";
import { Scan } from "./routes/Scan";
import { Report } from "./routes/Report";
import { History } from "./routes/History";

export const router = createBrowserRouter([
  {
    path: "/",
    Component: Layout,
    children: [
      { index: true, Component: Home },
      { path: "scan", Component: Scan },
      { path: "report", Component: Report },
      { path: "history", Component: History },
      { 
        path: "*", 
        Component: () => (
          <div className="flex-1 flex flex-col items-center justify-center text-slate-500">
            <h1 className="text-2xl font-bold text-slate-900 mb-2">Page Not Found</h1>
            <p>The requested page doesn't exist.</p>
          </div>
        ) 
      },
    ],
  },
]);