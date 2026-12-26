import {
  CloseOutlined,
  FileExcelFilled,
  FileImageFilled,
  FilePdfFilled,
  FilePptFilled,
  FileTextFilled,
  FileUnknownFilled,
  FileWordFilled,
  FileZipFilled,
  FolderOpenOutlined,
  SoundFilled,
  VideoCameraFilled,
} from '@ant-design/icons'
import { Alert, Button, Input, Progress, Select, Tag, Tooltip } from 'antd'
import { useState } from 'react'
import type { JobEvent, SourceFile } from './api'
import { describeProblem, topicFor, type Topic, type Translate } from './i18n'

export interface Item {
  id: string
  file: SourceFile
  target: string | null
  jobId: string | null
  job: JobEvent | null
  /** Doar pentru arhive. */
  password?: string
  /** Utilizatorul a ales să continue, deși arhiva este suspectă. */
  force?: boolean
}

export type Confirmation = Pick<Item, 'password' | 'force'>

const ICONS = {
  pdf: <FilePdfFilled style={{ color: '#e5484d' }} />,
  document: <FileWordFilled style={{ color: '#2f6fed' }} />,
  text: <FileTextFilled style={{ color: '#52617a' }} />,
  sheet: <FileExcelFilled style={{ color: '#1a8a4c' }} />,
  slides: <FilePptFilled style={{ color: '#d2541b' }} />,
  image: <FileImageFilled style={{ color: '#0f8a72' }} />,
  audio: <SoundFilled style={{ color: '#c2410c' }} />,
  video: <VideoCameraFilled style={{ color: '#8e4ec6' }} />,
  archive: <FileZipFilled style={{ color: '#a16207' }} />,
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

const GROUPS = [
  ['groupDocuments', ['pdf', 'docx', 'doc', 'odt', 'rtf', 'txt', 'html', 'md', 'epub']],
  ['groupTables', ['xlsx', 'xls', 'ods', 'csv']],
  ['groupSlides', ['pptx', 'ppt', 'odp']],
  ['groupImages', ['jpg', 'png', 'webp', 'bmp', 'tiff', 'gif', 'heic', 'avif']],
  ['groupVideo', ['mp4', 'mkv', 'avi', 'mov', 'webm', 'wmv']],
  ['groupAudio', ['mp3', 'wav', 'm4a', 'flac', 'ogg', 'opus', 'wma']],
  ['groupArchives', ['folder', 'zip', '7z', 'tar', 'tar.gz']],
] as const

/** Formatele pe grupe. Grupa formatului propus este prima. */
function targetOptions(targets: string[], t: Translate) {
  const groups = GROUPS.map(([label, members]) => ({
    label: t(label),
    options: targets
      .filter((ext) => (members as readonly string[]).includes(ext))
      .map((ext) => ({ value: ext, label: ext === 'folder' ? t('folder') : ext.toUpperCase() })),
  })).filter((group) => group.options.length > 0)
  const isFirst = (group: (typeof groups)[number]) =>
    group.options.some((option) => option.value === targets[0])
  return [...groups.filter(isFirst), ...groups.filter((group) => !isFirst(group))]
}

function PasswordForm({ item, t, onSubmit }: { item: Item; t: Translate; onSubmit: (password: string) => void }) {
  const [password, setPassword] = useState('')
  return (
    <form
      className="password"
      onSubmit={(event) => {
        event.preventDefault()
        if (password) onSubmit(password)
      }}
    >
      <Input.Password
        autoFocus
        autoComplete="off"
        aria-label={t('passwordFor', { name: item.file.name })}
        placeholder={t('password')}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <Button type="primary" htmlType="submit" disabled={!password}>
        {t('continue')}
      </Button>
    </form>
  )
}

interface Props {
  item: Item
  language: string
  t: Translate
  onTarget: (target: string) => void
  onConvert: (confirmation?: Confirmation) => void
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
  const problem = job?.status === 'error' ? job.error : undefined
  const needsPassword = problem?.code === 'password_archive' || problem?.code === 'wrong_password'
  const packing = file.sources && file.kind === 'archive'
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
          <strong title={file.sources ? undefined : file.path}>{file.name}</strong>
          <span>
            {file.ext && <Tag>{file.ext.toUpperCase()}</Tag>}
            {formatSize(file.size, language)}
          </span>
          <span className="card-folder">{file.folder}</span>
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
                options={targetOptions(file.targets, t)}
                popupMatchSelectWidth={150}
                listHeight={360}
              />
            </label>
            {busy ? (
              <Button onClick={onCancel}>{t('stop')}</Button>
            ) : (
              <Button type={output ? 'default' : 'primary'} onClick={() => onConvert()}>
                {t(target === 'folder' ? 'extract' : packing ? 'pack' : 'convert')}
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
      {problem && (
        <Alert
          type={problem.code === 'suspicious_archive' || problem.code === 'password_archive' ? 'warning' : 'error'}
          showIcon
          title={describeProblem(t, 'err', problem)}
          action={
            <span className="card-actions">
              {problem.code === 'suspicious_archive' && (
                <Button size="small" onClick={() => onConvert({ force: true })}>
                  {t('continueAnyway')}
                </Button>
              )}
              {helpLink(topicFor(problem))}
            </span>
          }
        />
      )}
      {needsPassword && <PasswordForm item={item} t={t} onSubmit={(password) => onConvert({ password })} />}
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
