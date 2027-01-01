module.exports = {
  sourceType: 'script',
  presets: [
    ['@babel/preset-env', {
      targets: { chrome: '47' },
      forceAllTransforms: true,
      modules: false,
      useBuiltIns: false
    }]
  ]
};
