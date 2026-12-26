import type { Problem } from './i18n'

export interface SourceFile {
  path: string
  name: string
  folder: string
  ext: string
  size: number
  kind: 'pdf' | 'document' | 'text' | 'sheet' | 'slides' | 'image' | 'audio' | 'video' | 'archive' | null
  targets: string[]
  /** Doar pentru cardul care unește mai multe fișiere: imagini în PDF sau orice într-o arhivă. */
  sources?: string[]
}

export interface JobEvent {
  jobId: string
  status: 'running' | 'done' | 'error' | 'cancelled'
  progress?: number | null
  error?: Problem
  output?: string
  outputName?: string
  warnings?: Problem[]
}

export interface DropEvent {
  files: SourceFile[]
  skipped: number
}

interface BackendApi {
  get_info(): Promise<{ engines: string[]; language: string; clean_metadata: boolean }>
  set_language(language: string): Promise<void>
  set_clean_metadata(clean: boolean): Promise<void>
  pick_files(supportedLabel: string, allLabel: string): Promise<SourceFile[]>
  pick_folder(): Promise<string | null>
  convert(
    jobId: string,
    path: string,
    target: string,
    folder: string | null,
    password: string | null,
    force: boolean,
  ): Promise<void>
  merge_images(jobId: string, paths: string[], name: string, folder: string | null): Promise<void>
  pack(jobId: string, paths: string[], target: string, name: string, folder: string | null): Promise<void>
  cancel(jobId: string): Promise<void>
  open_result(path: string): Promise<boolean>
  reveal_result(path: string): Promise<boolean>
}

declare global {
  interface Window {
    pywebview?: { api: BackendApi }
  }
  interface WindowEventMap {
    'convertall:job': CustomEvent<JobEvent>
    'convertall:files': CustomEvent<DropEvent>
  }
}

const ready = new Promise<void>((resolve) => {
  if (typeof window.pywebview?.api?.get_info === 'function') resolve()
  else window.addEventListener('pywebviewready', () => resolve(), { once: true })
})

/** Partea de Python, disponibilă după ce fereastra s-a încărcat. */
export async function backend(): Promise<BackendApi> {
  await ready
  return window.pywebview!.api
}
