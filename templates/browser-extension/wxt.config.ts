import { defineConfig } from 'wxt'

export default defineConfig({
  srcDir: 'src',
  modules: ['@wxt-dev/module-react'],
  manifest: {
    name: 'My App',
    description: 'Shows how long Wikipedia articles take to read.',
    // Ask for as little as possible: people see this list, and stores check it.
    permissions: ['storage'],
    browser_specific_settings: {
      gecko: {
        // Firefox needs an id that never changes. It only has to look like an email address.
        id: 'browser-extension@example.com',
        data_collection_permissions: { required: ['none'] },
      },
    },
  },
})
