/* Device-to-device sync stub. WebRTC data channel with QR signalling lands in phase 4. */
(function (global) {
  "use strict";
  global.OmnevumSync = {
    schemaVersion: 0,
    status: "planned",
    describe: function () {
      return "QR-offered session description, RTCPeerConnection data channel, no relay server.";
    }
  };
})(typeof globalThis !== "undefined" ? globalThis : window);