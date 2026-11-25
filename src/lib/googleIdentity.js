let loadingPromise
export function loadGoogleIdentity() {
  if (window.google?.accounts?.id) return Promise.resolve(window.google)
  if (loadingPromise) return loadingPromise
  loadingPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector('script[data-google-identity]')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.google), { once: true })
      existing.addEventListener('error', reject, { once: true })
      return
    }
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.async = true
    script.defer = true
    script.dataset.googleIdentity = '1'
    script.onload = () => resolve(window.google)
    script.onerror = reject
    document.head.appendChild(script)
  })
  return loadingPromise
}

export async function requestGoogleCredential() {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID
  if (!clientId) throw new Error('Falta VITE_GOOGLE_CLIENT_ID en el .env del frontend.')
  const google = await loadGoogleIdentity()
  return new Promise((resolve, reject) => {
    let settled = false
    google.accounts.id.initialize({
      client_id: clientId,
      callback: ({ credential }) => {
        settled = true
        if (credential) resolve(credential)
        else reject(new Error('Google no devolvió una credencial.'))
      },
      cancel_on_tap_outside: false,
    })
    google.accounts.id.prompt((notification) => {
      if (!settled && (notification.isNotDisplayed?.() || notification.isSkippedMoment?.())) {
        reject(new Error('No se pudo abrir el acceso de Google. Revisa el Client ID y los orígenes autorizados.'))
      }
    })
  })
}
