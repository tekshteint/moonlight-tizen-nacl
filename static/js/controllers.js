var Controller = (function() {
  var pollingInterval = null;

  var gamepads = {};

  function Button(button) {
    this.value = button.value;
    this.pressed = button.pressed;
  }

  function Gamepad(gamepad) {
    this.buttons = gamepad.buttons.map((button) => new Button(button));
  }

  Gamepad.prototype.analyzeButtons = function(newButtons) {
    if (this.buttons.length !== newButtons.length) {
      console.error('New buttons layout does not match saved one');
      return;
    }

    for (var i = 0; i < newButtons.length; ++i) {
      if (this.buttons[i].pressed !== newButtons[i].pressed) {
        window.dispatchEvent(
            new CustomEvent('gamepadbuttonpressed',
                {
                  detail: {
                    key: i,
                    pressed: newButtons[i].pressed,
                  },
                }));
      }
    }

    this.buttons = newButtons.map((button) => new Button(button));
  };

  function gamepadConnected(gamepad) {
    gamepads[gamepad.index] = new Gamepad(gamepad);
  }

  function gamepadDisconnected(gamepad) {
    delete gamepad[gamepad.index];
  }

  function analyzeGamepad(gamepad) {
    var index = gamepad.index;
    var pGamepad = gamepads[index];

    if (pGamepad) {
      pGamepad.analyzeButtons(gamepad.buttons);
    }
  }

  function pollGamepads() {
    var gamepads =
        navigator.getGamepads ?
          navigator.getGamepads() :
          (navigator.webkitGetGamepads ? navigator.webkitGetGamepads : []);

    if (!gamepads) {
      return;
    }

    for (var gamepad of gamepads) {
      if (gamepad) {
        analyzeGamepad(gamepad);
      }
    }
  }

  function startWatching() {
    if (!pollingInterval) {
      window.addEventListener('gamepadconnected', function(e) {
        gamepadConnected(e.gamepad);
      });
      window.addEventListener('gamepaddisconnected', function(e) {
        gamepadDisconnected(e.gamepad);
      });
      pollingInterval = setInterval(pollGamepads, 5);
    }
  }

  function stopWatching() {
    if (pollingInterval) {
      clearInterval(pollingInterval);
      pollingInterval = null;
    }
  }

  return {startWatching, stopWatching};
})();

function remoteControllerHandler(e) {
  var keyCode = e.keyCode;

  if (keyCode === tvKey.KEY_RED && isInGame) {
    sendMessage('stopRequest');
    return;
  }
  if (e.defaultPrevented || isInGame) {
    return;
  }
  // Leave caret movement, text entry, and IME activation to the input.
  if (e.target && e.target.id === 'dialogInputHost' &&
      (keyCode === tvKey.KEY_LEFT || keyCode === tvKey.KEY_RIGHT ||
      keyCode === tvKey.KEY_ENTER || keyCode === tvKey.KEY_REMOTE_ENTER)) {
    return;
  }

  switch (keyCode) {
      case tvKey.KEY_UP:
          Navigation.up();
          break;
      case tvKey.KEY_DOWN:
          Navigation.down();
          break;
      case tvKey.KEY_LEFT:
          Navigation.left();
          break;
      case tvKey.KEY_RIGHT:
          Navigation.right();
          break;
      case tvKey.KEY_ENTER:
      case tvKey.KEY_REMOTE_ENTER:
          Navigation.accept();
          break;
      case tvKey.KEY_RETURN:
          Navigation.back();
          break;
      case tvKey.KEY_RED:
          sendMessage('stopRequest');
          break;
      case tvKey.KEY_GREEN:
          Navigation.startBtn();
          break;
      default:
          // The TV handles volume and mute without app registration.
          return;
  }
  e.preventDefault();
}
