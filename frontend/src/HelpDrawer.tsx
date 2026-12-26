import { Collapse, Drawer } from 'antd'
import { FAQ, type Topic, type Translate } from './i18n'

interface Props {
  open: boolean
  topic: Topic | null
  t: Translate
  onTopic: (topic: Topic | null) => void
  onClose: () => void
}

/** Punctul de informare: pașii de folosire și soluții la problemele obișnuite. */
export function HelpDrawer({ open, topic, t, onTopic, onClose }: Props) {
  return (
    <Drawer title={t('help')} open={open} onClose={onClose} size={420}>
      <div className="help">
        <h2>{t('helpSteps')}</h2>
        <ol>
          <li>{t('helpStep1')}</li>
          <li>{t('helpStep2')}</li>
          <li>{t('helpStep3')}</li>
          <li>{t('helpStep4')}</li>
        </ol>
        <h2>{t('helpProblems')}</h2>
        <Collapse
          accordion
          activeKey={topic ?? undefined}
          onChange={(keys) => onTopic((keys[0] as Topic | undefined) ?? null)}
          items={FAQ.map((key) => ({
            key,
            label: t(`faq${key}Q`),
            children: t(`faq${key}A`),
          }))}
        />
        <p className="help-note">{t('helpPrivacy')}</p>
      </div>
    </Drawer>
  )
}
