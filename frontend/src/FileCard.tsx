import {
  CloseOutlined,
  FileMarkdownFilled,
  FilePdfFilled,
  FileUnknownFilled,
  FileWordFilled,
  FolderOpenOutlined,
  VideoCameraFilled,
} from '@ant-design/icons'
import { Alert, Button, Progress, Select, Tag, Tooltip } from 'antd'
import type { JobEvent, SourceFile } from './api'
import { describeProblem, topicFor, type Topic, type Translate } from './i18n'

export interface Item {
  id: string
  file: SourceFile
  target: string | null
  jobId: string | null
  job: JobEvent | null
}

const ICONS = {
  pdf: <FilePdfFilled style={{ color: '#e5484d' }} />,
  document: <FileWordFilled style={{ color: '#2f6fed' }} />,
  markdown: <FileMarkdownFilled style={{ color: '#0f8a72' }} />,
  video: <VideoCameraFilled style={{ color: '#8e4ec6' }} />,
  unknown: <FileUnknownFilled style={{ color: '#8c8c8c' }} />,
}

function formatSize(bytes: number, language: string): string {
  const units = ['B', 'KB', 'MB', 'GB']
  let value = bytes
  let unit = 0
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024
    unit += 1
  }
  const digits = unit > 0 && value < 10 ? 1 : 0
  return `${value.toLocaleString(language, { maximumFractionDigits: digits })} ${units[unit]}`
}

interface Props {
  item: Item
  language: string
  t: Translate
  onTarget: (target: string) => void
  onConvert: () => void
  onCancel: () => void
  onRemove: () => void
  onOpen: (path: string) => void
  onReveal: (path: string) => void
  onHelp: (topic: Topic) => void
}

export function FileCard(props: Props) {
  const { item, language, t, onTarget, onConvert, onCancel, onRemove, onOpen, onReveal, onHelp } = props
  const { file, target, jobId, job } = item
  const busy = jobId !== null
  const output = job?.status === 'done' ? job.output : undefined
  const warnings = job?.warnings ?? []
  const helpLink = (topic: Topic) => (
    <Button size="small" type="link" onClick={() => onHelp(topic)}>
      {t('helpThis')}
    </Button>
  )

  return (
    <li className="card">
      <div className="card-row">
        <span className="card-icon">{ICONS[file.kind ?? 'unknown']}</span>
        <div className="card-name">
          <strong title={file.path}>{file.name}</strong>
          <span>
            {file.ext && <Tag>{file.ext.toUpperCase()}</Tag>}
            {formatSize(file.size, language)}
          </span>
        </div>
        {file.targets.length > 0 && (
          <>
            <label className="card-target">
              <span>{t('to')}</span>
              <Select
                aria-label={t('newFormat', { name: file.name })}
                value={target}
                disabled={busy}
                onChange={onTarget}
                options={file.targets.map((ext) => ({ value: ext, label: ext.toUpperCase() }))}
              />
            </label>
            {busy ? (
              <Button onClick={onCancel}>{t('stop')}</Button>
            ) : (
              <Button type={output ? 'default' : 'primary'} onClick={onConvert}>
                {t('convert')}
              </Button>
            )}
          </>
        )}
        <Tooltip title={t('remove')}>
          <Button
            type="text"
            aria-label={t('removeFile', { name: file.name })}
            icon={<CloseOutlined />}
            disabled={busy}
            onClick={onRemove}
          />
        </Tooltip>
      </div>

      {file.targets.length === 0 && (
        <Alert type="info" showIcon title={t('unknownType')} />
      )}
      {busy && !job && <p className="card-note">{t('waiting')}</p>}
      {busy && job && typeof job.progress === 'number' && (
        <Progress percent={job.progress} aria-label={t('progress', { name: file.name })} />
      )}
      {busy && job && typeof job.progress !== 'number' && (
        <Progress
          percent={100}
          status="active"
          aria-label={t('progress', { name: file.name })}
          format={() => t('working')}
        />
      )}
      {job?.status === 'cancelled' && <p className="card-note">{t('cancelled')}</p>}
      {job?.status === 'error' && job.error && (
        <Alert
          type="error"
          showIcon
          title={describeProblem(t, 'err', job.error)}
          action={helpLink(topicFor(job.error))}
        />
      )}
      {output && (
        <Alert
          type={warnings.length ? 'warning' : 'success'}
          showIcon
          title={
            <>
              {t('ready')} <strong>{job?.outputName}</strong>
            </>
          }
          description={
            warnings.length > 0 && (
              <>
                {warnings.map((warning) => describeProblem(t, 'warn', warning)).join(' ')}
                {helpLink(topicFor(warnings[0]))}
              </>
            )
          }
          action={
            <span className="card-actions">
              <Button size="small" onClick={() => onOpen(output)}>
                {t('open')}
              </Button>
              <Button size="small" icon={<FolderOpenOutlined />} onClick={() => onReveal(output)}>
                {t('showInFolder')}
              </Button>
            </span>
          }
        />
      )}
    </li>
  )
}
