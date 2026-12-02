import { StrictMode } from "react"
import { createRoot } from "react-dom/client"

import Ap from "./ap"

createRoot(document.getElementById("rt")!).render(
  <StrictMode>
    <Ap />
  </StrictMode>,
)
