type Tw = {
  initData: string
  initDataUnsafe: { user?: { first_name?: string; username?: string } }
  ready: () => void
  expand: () => void
  openLink: (u: string) => void
  openInvoice?: (u: string, cb?: (s: string) => void) => void
  HapticFeedback?: { notificationOccurred: (t: string) => void }
  setHeaderColor?: (c: string) => void
  enableClosingConfirmation?: () => void
}

export const tw = (): Tw | null =>
  (window as unknown as { Telegram?: { WebApp?: Tw } }).Telegram?.WebApp ?? null

export const hp = (t: "success" | "error") => tw()?.HapticFeedback?.notificationOccurred(t)
