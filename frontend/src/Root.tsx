import { App as AntApp, ConfigProvider } from 'antd'
import enUS from 'antd/locale/en_US'
import frFR from 'antd/locale/fr_FR'
import itIT from 'antd/locale/it_IT'
import roRO from 'antd/locale/ro_RO'
import trTR from 'antd/locale/tr_TR'
import { useEffect, useState } from 'react'
import App from './App'
import type { Language } from './i18n'

const LOCALES = { ro: roRO, en: enUS, fr: frFR, it: itIT, tr: trTR }

export function Root() {
  const [language, setLanguage] = useState<Language>('ro')

  useEffect(() => {
    document.documentElement.lang = language
  }, [language])

  return (
    <ConfigProvider
      locale={LOCALES[language]}
      theme={{ token: { colorPrimary: '#2f54eb', colorLink: '#1d39c4', borderRadius: 8 } }}
    >
      <AntApp>
        <App language={language} onLanguage={setLanguage} />
      </AntApp>
    </ConfigProvider>
  )
}
