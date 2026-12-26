import {
  FilePdfOutlined,
  FileZipOutlined,
  FolderOutlined,
  InboxOutlined,
  PlusOutlined,
  QuestionCircleOutlined,
} from '@ant-design/icons'
import { App as AntApp, Button, Checkbox, Dropdown, Select } from 'antd'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { backend, type DropEvent, type JobEvent, type SourceFile } from './api'
import './App.css'
import { FileCard, type Confirmation, type Item } from './FileCard'
import { HelpDrawer } from './HelpDrawer'
import { engineName, isLanguage, LANGUAGES, translator, type Language, type Topic } from './i18n'

const ARCHIVES = ['zip', '7z', 'tar', 'tar.gz']

interface Props {
  language: Language
  onLanguage: (language: Language) => void
}

function App({ language, onLanguage }: Props) {
  const t = useMemo(() => translator(language), [language])
  const { message } = AntApp.useApp()
  const [items, setItems] = useState<Item[]>([])
  const [folder, setFolder] = useState<string | null>(null)
  const [engines, setEngines] = useState<string[] | null>(null)
  const [cleanMetadata, setCleanMetadata] = useState(true)
  const [dragging, setDragging] = useState(false)
  const [helpOpen, setHelpOpen] = useState(false)
  const [helpTopic, setHelpTopic] = useState<Topic | null>(null)

  const update = useCallback((id: string, change: Partial<Item>) => {
    setItems((all) => all.map((item) => (item.id === id ? { ...item, ...change } : item)))
  }, [])

  const addFiles = useCallback((files: SourceFile[]) => {
    setItems((all) => {
      // Cele adăugate acum ajung sus, chiar dacă erau deja în listă.
      const known = new Map(all.map((item) => [item.file.path, item]))
      const added = files.map(
        (file) =>
          known.get(file.path) ?? {
            id: crypto.randomUUID(),
            file,
            target: file.targets[0] ?? null,
            jobId: null,
            job: null,
          },
      )
      return [...added, ...all.filter((item) => !added.includes(item))]
    })
    if (files.length) window.scrollTo({ top: 0 })
  }, [])

  useEffect(() => {
    backend()
      .then((api) => api.get_info())
      .then((info) => {
        setEngines(info.engines)
        setCleanMetadata(info.clean_metadata)
        if (isLanguage(info.language)) onLanguage(info.language)
      })
  }, [onLanguage])

  useEffect(() => {
    const onJob = ({ detail }: CustomEvent<JobEvent>) => {
      setItems((all) =>
        all.map((item) =>
          item.jobId === detail.jobId
            ? { ...item, job: detail, jobId: detail.status === 'running' ? item.jobId : null }
            : item,
        ),
      )
    }
    const onFiles = ({ detail }: CustomEvent<DropEvent>) => {
      addFiles(detail.files)
      if (detail.skipped > 0) {
        message.warning(t('foldersSkipped'))
      }
    }
    window.addEventListener('convertall:job', onJob)
    window.addEventListener('convertall:files', onFiles)
    return () => {
      window.removeEventListener('convertall:job', onJob)
      window.removeEventListener('convertall:files', onFiles)
    }
  }, [addFiles, message, t])

  useEffect(() => {
    // Python primește fișierele; aici doar permitem drop-ul și arătăm zona activă.
    const onOver = (event: DragEvent) => {
      event.preventDefault()
      setDragging(true)
    }
    const onLeave = (event: DragEvent) => {
      if (event.relatedTarget === null) setDragging(false)
    }
    const onDrop = (event: DragEvent) => {
      event.preventDefault()
      setDragging(false)
    }
    window.addEventListener('dragover', onOver)
    window.addEventListener('dragleave', onLeave)
    window.addEventListener('drop', onDrop)
    return () => {
      window.removeEventListener('dragover', onOver)
      window.removeEventListener('dragleave', onLeave)
      window.removeEventListener('drop', onDrop)
    }
  }, [])

  const changeLanguage = async (chosen: Language) => {
    onLanguage(chosen)
    await (await backend()).set_language(chosen)
  }

  const changeCleanMetadata = async (clean: boolean) => {
    setCleanMetadata(clean)
    await (await backend()).set_clean_metadata(clean)
  }

  const showHelp = (topic: Topic | null) => {
    setHelpTopic(topic)
    setHelpOpen(true)
  }

  const pickFiles = async () => {
    const api = await backend()
    addFiles(await api.pick_files(t('supportedFiles'), t('allFiles')))
  }

  const pickFolder = async () => {
    const chosen = await (await backend()).pick_folder()
    if (chosen) setFolder(chosen)
  }

  const convert = async (item: Item, confirmation: Confirmation = {}) => {
    if (!item.target) return
    const { password, force } = { ...item, ...confirmation }
    const jobId = crypto.randomUUID()
    update(item.id, { jobId, job: null, password, force })
    const api = await backend()
    if (item.file.sources && item.file.kind === 'archive') {
      await api.pack(jobId, item.file.sources, item.target, item.file.name, folder)
    } else if (item.file.sources) {
      await api.merge_images(jobId, item.file.sources, item.file.name.replace(/\.pdf$/, ''), folder)
    } else {
      await api.convert(jobId, item.file.path, item.target, folder, password ?? null, force ?? false)
    }
  }

  const images = items.filter((item) => item.file.kind === 'image' && !item.file.sources)

  const originals = items.filter((item) => !item.file.sources)

  /** Un card nou care unește mai multe fișiere din listă, în ordinea în care apar. */
  const merge = (from: Item[], about: Pick<SourceFile, 'name' | 'kind' | 'targets'>, target: string) => {
    const names = from.map((item) => item.file.name)
    const file: SourceFile = {
      path: crypto.randomUUID(),
      ...about,
      folder: t('mergedFrom', { names: names.slice(0, 5).join(', ') + (names.length > 5 ? '…' : '') }),
      ext: '',
      size: from.reduce((total, item) => total + item.file.size, 0),
      sources: from.map((item) => item.file.path),
    }
    const item: Item = { id: crypto.randomUUID(), file, target, jobId: null, job: null }
    setItems((all) => [item, ...all])
    window.scrollTo({ top: 0 })
    return convert(item)
  }

  const mergeImages = () =>
    merge(images, { name: `${t('mergedName')}.pdf`, kind: 'pdf', targets: ['pdf'] }, 'pdf')
  const packFiles = (target: string) =>
    merge(originals, { name: t('packedName'), kind: 'archive', targets: ARCHIVES }, target)

  const cancel = async (item: Item) => {
    if (item.jobId) await (await backend()).cancel(item.jobId)
  }

  const launch = async (path: string, reveal: boolean) => {
    const api = await backend()
    const found = await (reveal ? api.reveal_result(path) : api.open_result(path))
    if (!found) message.error(t('resultMissing'))
  }

  const wordEngine = engines?.find((engine) => engine !== 'excel' && engine !== 'powerpoint')
  const waiting = items.filter((item) => item.target && !item.jobId && item.job?.status !== 'done')

  return (
    <div className="page">
      <header>
        <div>
          <h1>Convert All</h1>
          <p>{t('tagline')}</p>
        </div>
        <div className="header-actions">
          <Select
            aria-label={t('language')}
            value={language}
            onChange={changeLanguage}
            options={Object.entries(LANGUAGES).map(([value, label]) => ({
              value: value as Language,
              label,
            }))}
          />
          <Button icon={<QuestionCircleOutlined />} onClick={() => showHelp(null)}>
            {t('help')}
          </Button>
        </div>
      </header>

      <main>
        <button
          type="button"
          className={`drop${dragging ? ' drop-active' : ''}${items.length ? ' drop-small' : ''}`}
          onClick={pickFiles}
        >
          {items.length ? <PlusOutlined /> : <InboxOutlined />}
          <strong>{t(dragging ? 'dropHere' : 'dropOrClick')}</strong>
          {!items.length && <span>{t('formats')}</span>}
        </button>

        {items.length > 0 && (
          <ul className="cards">
            {items.map((item) => (
              <FileCard
                key={item.id}
                item={item}
                language={language}
                t={t}
                onTarget={(target) => update(item.id, { target, job: null })}
                onConvert={(confirmation) => convert(item, confirmation)}
                onCancel={() => cancel(item)}
                onRemove={() => setItems((all) => all.filter((other) => other.id !== item.id))}
                onOpen={(path) => launch(path, false)}
                onReveal={(path) => launch(path, true)}
                onHelp={showHelp}
              />
            ))}
          </ul>
        )}
      </main>

      <footer>
        <div className="save-to">
          <FolderOutlined />
          <span title={folder ?? undefined}>
            {folder ? t('saveIn', { folder }) : t('saveNextTo')}
          </span>
          <Button size="small" type="link" onClick={pickFolder}>
            {t('change')}
          </Button>
          {folder && (
            <Button size="small" type="link" onClick={() => setFolder(null)}>
              {t('nextToOriginal')}
            </Button>
          )}
        </div>
        <div className="footer-actions">
          {images.length > 1 && (
            <Button icon={<FilePdfOutlined />} onClick={mergeImages}>
              {t('mergeImages', { count: images.length })}
            </Button>
          )}
          {originals.length > 1 && (
            <Dropdown
              trigger={['click']}
              menu={{
                items: ARCHIVES.map((ext) => ({ key: ext, label: ext.toUpperCase() })),
                onClick: ({ key }) => packFiles(key),
              }}
            >
              <Button icon={<FileZipOutlined />}>{t('packFiles', { count: originals.length })}</Button>
            </Dropdown>
          )}
          {waiting.length > 1 && (
            <Button type="primary" onClick={() => waiting.forEach((item) => convert(item))}>
              {t('convertAll', { count: waiting.length })}
            </Button>
          )}
        </div>
        {items.some((item) => item.file.kind === 'video' || item.file.kind === 'image') && (
          <Checkbox
            className="clean"
            checked={cleanMetadata}
            onChange={(event) => changeCleanMetadata(event.target.checked)}
          >
            {t('cleanMetadata')}
          </Checkbox>
        )}
        {engines && (
          <p className="engines">
            {wordEngine && wordEngine !== 'dxpdf'
              ? t('engineUsed', { engine: engineName(t, wordEngine) })
              : t('noOffice')}
          </p>
        )}
      </footer>

      <HelpDrawer
        open={helpOpen}
        topic={helpTopic}
        t={t}
        onTopic={setHelpTopic}
        onClose={() => setHelpOpen(false)}
      />
    </div>
  )
}

export default App
