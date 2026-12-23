#!/usr/bin/env bash
# يبني engine/history.js من engine/history. لا يحتاجه الاستوديو عند التشغيل، فالملف المبني مرفوع معه.
# يلزم: react وreact-dom وesbuild. مثال: NODE_PATH=…/node_modules ESBUILD=…/esbuild bash build.sh
cd "$(dirname "$0")" && "${ESBUILD:-esbuild}" entry.tsx --bundle --minify --format=iife --jsx=automatic --charset=utf8 --define:process.env.NODE_ENV='"production"' --alias:remotion=./shim.tsx --outfile=../history.js
