<p align=left>
	<a href="https://discord.gg/zHafSd3bTw">
		<img src="https://discordapp.com/api/guilds/1196915612522393651/widget.png?style=banner2" alt="Discord Banner 2"/> 
	</a>
</p>

## Moonlight-Tizen-NaCl
GameStream client for Samsung Smart TV's running Tizen OS (3.0 to 6.0) 

### Tizen 3.0 compatibility candidate

This community compatibility patch builds the frontend as ES5 classic scripts for
2017 Samsung TVs running Tizen 3.0 (Chromium M47). On the reported TV, the native
plugin loaded while the browser rejected the scripts that register the UI
handlers. The private build reuses the installed release's ARM NaCl executable.
TV installation, Sunshine pairing, streaming, and DualShock 4 forwarding are
pending hardware testing. Other models in the upstream Tizen 3.0–6.0 range also
need regression testing.

Use the Node version in `.node-version`, its accompanying npm, and Python 3.9 or
later. For a local test, provide the exact original `MoonlightNaCl.wgt` used by
the port. In PowerShell, from the repository root:

```powershell
npm ci --ignore-scripts
npm test
python scripts/test-legacy-wgt.py
python scripts/build-legacy-wgt.py .\tv_streaming\MoonlightNaCl.wgt
```

Select `dist/MoonlightNaCl-0.9.3-tizen3-unsigned.wgt` as a custom WGT in
[Apps2Samsung](https://github.com/Apps2Samsung/Apps2Samsung). The installer
signs it locally for your TV. Version `0.9.3` is a private upgrade test for the
original widget's `0.9.2` app identity. Use the existing Samsung certificate and
leave the uninstall-first option off to preserve settings during an upgrade.

See the [testing and release checklist](docs/tizen3-testing.md) for the original
WGT checksum, installer options, troubleshooting, and TV acceptance steps.

Run `npm run build:frontend` for the frontend alone. It writes to `dist/frontend`.
The source Dockerfile runs the same frontend build before packaging with the
native executable built from source.

### Note
As a non-developer with limited coding knowledge, I do my best to maintain the repository and address issues. If you encounter problems, please report them in the issue section. While I can't guarantee a solution, I will certainly investigate.
This project is delivered as a POC, don't expect good performances and a fully working environement. 

I've spent a lot of time trying to make this work for older TVs, hopefully someone that is much more talented than me can improve the app ! 

### Build from source 
- Install pepper SDK 
- Clone the repo and `make` inside the folder. 

I couldn't get the pepper SDK to generate a correct file for NaCl especially the .nmf so i provide a modified .nmf to use for samsung port.

The build process generate a pnacl (.pexe) file which we need to translate to nacl (.nexe) and to arm

- `pnacl-translate -arch arm moonlight-chrome.pexe -o moonlight-chrome-arm.nexe `

This can then be used to package the app for samsung accordingly (see the docker file)

### Install the app
1. **Enable Developer Mode on Samsung Smart TV**:
   - Navigate to `Apps` panel, enter `12345` on the remote, turn on `Developer mode`, input your PC's IP, and restart the TV.
2. **Install and Launch Docker Image**:
   - Install Docker Desktop — [Installation Guide](https://docs.docker.com/desktop/)
   - Run in Windows PowerShell:
     ```
     docker run -it --rm ghcr.io/oneliberty/moonlight-tizen-nacl:samsung_nacl
     ```
3. **Install the Application**:
   - Connect to the TV via Smart Development Bridge, replacing `YOUR_TV_IP` with your TV's IP:
     ```
     sdb connect YOUR_TV_IP
     sdb devices
     ```
   - Install the app:
     ```
     tizen install -n MoonlightNaCl.wgt
     ```
     If you have multiple TVs connected, specify which TV to install by using this command instead:
     ```
     tizen install -n MoonlightNaCl.wgt -t YOUR_DEVICE_ID
     ```
     where `YOUR_DEVICE_ID` is the last column shown in `sdb devices`, something like `UE65NU7400`.
   - `exit`

4. **(Optional) Disable Developer Mode**:
   - Revisit the `Apps` panel to turn off Developer mode and restart the TV.

Moonlight should now be available under `Recent Apps` on your Samsung Smart TV.

>[!NOTE]
> `sdb` comes with tizen studio, so alternatively you can install tizen studio and use `sdb` to install it. 

## Contributing
- Contributions are welcome! Fork the repo, create pull requests, or open issues. If you find the project useful, consider giving it a star!
- Issues are welcomed, i wasn't able to test the app myself and i know there still are a lot of bugs, don't hesitate to report them. 

## Credits
- Moonlight for Chrome OS is developed and maintained by [Moonlight Developers](https://github.com/moonlight-stream/moonlight-chrome)
- Dockerfile have been readapted by [pablojrl123](https://github.com/pablojrl123/moonlight-tizen-docker)
- Huge thanks to [Phazeee](https://github.com/MrPhaze62) for doing all the testing for this version. 
- Thanks to [henry2fa](https://github.com/henryfa2) for the discord and more. 
