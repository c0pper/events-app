module.exports = {
  projects: [
    {
      displayName: 'unit',
      preset: 'jest-expo',
      testMatch: ['**/src/**/*.test.ts?(x)'],
      testPathIgnorePatterns: ['<rootDir>/src/__tests__/live-api.test.ts'],
    },
    {
      // The live wiring check runs the app's real fetch client against a
      // running API, so it needs Node's native fetch: jest-expo's setup
      // stubs global fetch for React Native tests. Only plain TS is imported
      // here, so a minimal TypeScript transform is enough (babel-preset-expo
      // would inject an ESM-only import of expo/virtual/env).
      displayName: 'live-api',
      testEnvironment: 'node',
      testMatch: ['<rootDir>/src/__tests__/live-api.test.ts'],
      transform: {
        '\\.[jt]sx?$': [
          'babel-jest',
          {
            babelrc: false,
            configFile: false,
            presets: ['@babel/preset-typescript'],
            plugins: ['@babel/plugin-transform-modules-commonjs'],
          },
        ],
      },
    },
  ],
};
