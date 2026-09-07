"use client";

import { loader, type EditorProps } from "@monaco-editor/react";
import MonacoEditor from "@monaco-editor/react";
import * as monaco from "monaco-editor";

type MonacoGlobal = typeof globalThis & {
  MonacoEnvironment?: {
    getWorker: (_moduleId: string, label: string) => Worker;
  };
};

const monacoGlobal = globalThis as MonacoGlobal;

monacoGlobal.MonacoEnvironment ??= {
  getWorker: () =>
    new Worker(new URL("monaco-editor/esm/vs/editor/editor.worker.js", import.meta.url), {
      type: "module",
    }),
};

loader.config({ monaco });

export function HdlEditor(props: EditorProps) {
  return <MonacoEditor {...props} />;
}
