import { useCallback, useEffect, useState } from "react"

import { ge, po } from "./api"
import type { Me, Pl, Pr, Py, Rf, Sb } from "./api"
import { hp, tw } from "./tg"
import "./ap.css"

const fd = (s?: string) =>
  s
    ? new Date(s).toLocaleString("ru-RU", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : ""

const gs = (n?: number) => (n && n > 0 ? `${n} ГБ` : "Без лимита")

export default function Ap() {
  const [me, setMe] = useState<Me | null>(null)
  const [pls, setPls] = useState<Pl[]>([])
  const [sb, setSb] = useState<Sb | null>(null)
  const [rf, setRf] = useState<Rf | null>(null)
  const [tb, setTb] = useState("sub")
  const [er, setEr] = useState("")
  const [bs, setBs] = useState(false)
  const [cd, setCd] = useState("")
  const [pc, setPc] = useState<number | null>(null)

  const ld = useCallback(async () => {
    const [m, p, s, r] = await Promise.all([
      ge<Me>("/me"),
      ge<Pl[]>("/plans"),
      ge<Sb>("/sub"),
      ge<Rf>("/ref"),
    ])
    setMe(m)
    setPls(p)
    setSb(s)
    setRf(r)
  }, [])

  useEffect(() => {
    const w = tw()
    w?.ready()
    w?.expand()
    w?.setHeaderColor?.("#0f1115")
    if (!w?.initData) {
      setEr("Откройте приложение через Telegram")
      return
    }
    ld().catch((e: Error) => setEr(e.message))
  }, [ld])

  const wt = useCallback(async (id: number) => {
    for (let i = 0; i < 90; i++) {
      await new Promise((r) => setTimeout(r, 2000))
      const p = await ge<Py>(`/pay/${id}`)
      if (p.st === "paid") return true
      if (p.st === "failed") return false
    }
    return false
  }, [])

  const pay = async (p: Pl, prov: string) => {
    setBs(true)
    setEr("")
    try {
      const d = await po<Py>("/pay", {
        pid: p.id,
        prov,
        promo: cd.trim() || undefined,
      })
      if (prov === "bal") {
        hp("success")
        await ld()
        setTb("sub")
        return
      }
      if (!d.url) {
        setEr("Ссылка на оплату не получена")
        return
      }
      const w = tw()
      if (prov === "stars" && w?.openInvoice) w.openInvoice(d.url, () => {})
      else w?.openLink(d.url)
      const ok = await wt(d.id)
      if (ok) {
        hp("success")
        await ld()
        setTb("sub")
      } else {
        setEr("Оплата не подтверждена. Проверьте позже в разделе «Подписка».")
      }
    } catch (e) {
      hp("error")
      setEr((e as Error).message)
    } finally {
      setBs(false)
    }
  }

  const tr = async () => {
    setBs(true)
    setEr("")
    try {
      await po("/trial")
      hp("success")
      await ld()
      setTb("sub")
    } catch (e) {
      hp("error")
      setEr((e as Error).message)
    } finally {
      setBs(false)
    }
  }

  const ap = async () => {
    if (!cd.trim()) return
    setEr("")
    try {
      const r = await po<Pr>("/promo", { cd: cd.trim() })
      setPc(r.pct)
    } catch (e) {
      setPc(null)
      setEr((e as Error).message)
    }
  }

  const cp = async (t?: string | null) => {
    if (!t) return
    try {
      await navigator.clipboard.writeText(t)
      setEr("Ссылка скопирована")
    } catch {
      setEr("Не удалось скопировать, выделите ссылку вручную")
    }
  }

  const sh = () => {
    const u = encodeURIComponent(rf?.link || "")
    const t = encodeURIComponent("LampVPN — быстрый VPN")
    tw()?.openLink(`https://t.me/share/url?url=${u}&text=${t}`)
  }

  return (
    <div className="pg">
      <header className="hd">
        <div>
          <div className="lg">LampVPN</div>
          <div className="sm">{me?.username ? `@${me.username}` : "Личный кабинет"}</div>
        </div>
        {me && <div className="bl">{me.bal} ₽</div>}
      </header>

      <nav className="tb">
        {[
          ["sub", "Подписка"],
          ["pl", "Тарифы"],
          ["rf", "Рефералка"],
        ].map(([k, t]) => (
          <button key={k} className={k === tb ? "tbt on" : "tbt"} onClick={() => setTb(k)}>
            {t}
          </button>
        ))}
      </nav>

      {er && <div className={er.includes("скопирована") ? "nt ok" : "nt er"}>{er}</div>}

      {!me && !er && <div className="ld">Загрузка…</div>}

      {me && tb === "sub" && (
        <main className="mn">
          {sb?.active ? (
            <section className="cd">
              <div className="rw">
                <span className="lbl">Тариф</span>
                <b>{sb.plan}</b>
              </div>
              <div className="rw">
                <span className="lbl">Действует до</span>
                <b>{fd(sb.expires)}</b>
              </div>
              <div className="rw">
                <span className="lbl">Осталось</span>
                <b>{sb.days} дн.</b>
              </div>
              <div className="rw">
                <span className="lbl">Лимит</span>
                <b>
                  {gs(sb.gb)} · {sb.dev} устр.
                </b>
              </div>
              {sb.url ? (
                <>
                  <div className="lbl mt">Ссылка для Happ</div>
                  <code className="cd2">{sb.url}</code>
                  <div className="row">
                    <button className="bt" onClick={() => cp(sb.url)}>
                      Скопировать
                    </button>
                    <button className="bt2" onClick={() => setTb("pl")}>
                      Продлить
                    </button>
                  </div>
                  <p className="sm2">
                    В Happ нажмите «Добавить подписку» и вставьте ссылку.
                  </p>
                </>
              ) : (
                <p className="sm2">Ссылка временно недоступна, обновите позже.</p>
              )}
            </section>
          ) : (
            <section className="cd">
              <div className="tt">Активной подписки нет</div>
              <p className="sm2">Выберите тариф, чтобы подключить VPN.</p>
              <button className="bt" onClick={() => setTb("pl")}>
                Выбрать тариф
              </button>
            </section>
          )}

          {me.trial && (
            <section className="cd">
              <div className="tt">3 дня бесплатно</div>
              <p className="sm2">Одноразовый пробный доступ для новых пользователей.</p>
              <button className="bt" disabled={bs} onClick={tr}>
                Активировать триал
              </button>
            </section>
          )}
        </main>
      )}

      {me && tb === "pl" && (
        <main className="mn">
          <div className="pr">
            <input
              className="in"
              value={cd}
              placeholder="Промокод"
              onChange={(e) => setCd(e.target.value)}
            />
            <button className="bt2" onClick={ap}>
              Применить
            </button>
          </div>
          {pc !== null && <div className="nt ok">Промокод применён: −{pc}%</div>}

          {pls.map((p) => (
            <section className="cd" key={p.id}>
              <div className="rw">
                <b className="tt">{p.nm}</b>
                <b className="pz">{p.pr} ₽</b>
              </div>
              <div className="sm2">
                {p.days} дн · {gs(p.gb)} · {p.dev} устр. · {p.pr_star} ⭐
              </div>
              <div className="row">
                <button className="bt" disabled={bs} onClick={() => pay(p, "bal")}>
                  Баланс
                </button>
                <button className="bt2" disabled={bs} onClick={() => pay(p, "cp")}>
                  CryptoBot
                </button>
                <button className="bt2" disabled={bs} onClick={() => pay(p, "stars")}>
                  Stars
                </button>
              </div>
            </section>
          ))}

          {!pls.length && <div className="cd">Тарифы временно недоступны.</div>}
        </main>
      )}

      {me && tb === "rf" && rf && (
        <main className="mn">
          <section className="cd">
            <div className="tt">Приглашайте друзей</div>
            <p className="sm2">Получайте {rf.pct}% с каждой покупки приглашённых.</p>
            <div className="rw">
              <span className="lbl">Приглашено</span>
              <b>{rf.count}</b>
            </div>
            <div className="rw">
              <span className="lbl">Заработано</span>
              <b>{rf.bonus} ₽</b>
            </div>
            <code className="cd2">{rf.link}</code>
            <div className="row">
              <button className="bt" onClick={() => cp(rf.link)}>
                Скопировать
              </button>
              <button className="bt2" onClick={sh}>
                Поделиться
              </button>
            </div>
          </section>
        </main>
      )}
    </div>
  )
}
