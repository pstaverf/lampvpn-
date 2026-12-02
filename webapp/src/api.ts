import { tw } from "./tg"

export type Pl = {
  id: number
  nm: string
  days: number
  gb: number
  dev: number
  pr: string
  pr_usdt: string
  pr_star: number
}

export type Sb = {
  active: boolean
  plan?: string
  expires?: string
  days?: number
  gb?: number
  dev?: number
  url?: string | null
}

export type Me = {
  id: number
  tg_id: number
  username: string | null
  lang: string
  bal: string
  trial: boolean
  ref_link: string
  sub: { active: boolean; plan: string; expires: string } | null
}

export type Rf = { link: string; count: number; bonus: string; pct: number }

export type Pr = { cd: string; pct: number }

export type Py = { id: number; st: string; amt?: string; cur?: string; url?: string }

const hd = (): Record<string, string> => {
  const w = tw()
  return w?.initData ? { "X-Init-Data": w.initData } : {}
}

const rq = async <T>(p: string, m: string, b?: unknown): Promise<T> => {
  const r = await fetch(`/api${p}`, {
    method: m,
    headers: { ...hd(), ...(b ? { "Content-Type": "application/json" } : {}) },
    body: b ? JSON.stringify(b) : undefined,
  })
  if (!r.ok) {
    let t = "Ошибка запроса"
    try {
      const d = (await r.json()) as { detail?: unknown }
      if (typeof d.detail === "string") t = d.detail
    } catch {
      t = "Ошибка запроса"
    }
    throw new Error(t)
  }
  return (await r.json()) as T
}

export const ge = <T>(p: string) => rq<T>(p, "GET")

export const po = <T>(p: string, b?: unknown) => rq<T>(p, "POST", b)
