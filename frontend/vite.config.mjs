import tailwindcss from '@tailwindcss/vite'
export default {plugins:[tailwindcss()],build:{emptyOutDir:false},server:{host:'127.0.0.1',proxy:{'/api':'http://127.0.0.1:8000','/stream':{target:'ws://127.0.0.1:8000',ws:true}}}}
