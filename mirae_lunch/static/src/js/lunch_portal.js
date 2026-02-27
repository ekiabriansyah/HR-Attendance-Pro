/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const { Component, whenReady } = owl;

class LunchPortal extends Component {
    setup() {
        this.orm = useService("orm");
        this.uiService = useService("ui");
        this.busService = this.env.services.bus_service;

        this.busService.addChannel("lunch_portal");
        this.busService.addEventListener("notification", this.onNotification.bind(this));
        this.busService.start();

        this.timeoutID = undefined;

        this.status = {
            OK: { bg: "rgba(153, 204, 255, 0.9)", icon: `<i class="fa fa-check-circle"></i>` },
            NG: { bg: "rgba(255, 204, 102, 0.9)", icon: `<i class="fa fa-exclamation-triangle"></i>` },
            NA: { bg: "rgba(206, 212, 218, 0.9)", icon: `<i class="fa fa-cog"></i>` },
        };

        this.message = [];

        /**
         * Load random messages
         * @returns {String}
         */
        this.randomMessage = function () {
            const index = Math.floor(Math.random() * this.message.length);
            return (this.message.length > 0) ? this.message[index] : "Welcome";
        };

        /**
         * Use Web Speech API to read out displayed data
         */
        this.reciteInfo = function () {
            if (window.hasOwnProperty("speechSynthesis")) {
                const voices = window.speechSynthesis.getVoices()
                    .filter((n) => {
                        if (n.lang.toString().startsWith("id")) return n;
                    })
                    .sort((a, b) => {
                        const aname = a.name.toUpperCase();
                        const bname = b.name.toUpperCase();
                        return (aname < bname) ? -1 : (aname == bname) ? 0 : 1;
                    });

                const emp = new SpeechSynthesisUtterance(document.querySelector(".o_mirae_lunch_portal_emp").textContent.trim());
                const msg = new SpeechSynthesisUtterance(document.querySelector(".o_mirae_lunch_portal_msg").textContent.trim());

                emp.lang = "id-ID";
                msg.lang = "id-ID";

                if (voices.length === 0) {
                    console.warn("No voice service found for language 'id-ID'.");
                }
                else {
                    emp.voice = voices[0];
                    msg.voice = voices[0];
                }

                window.speechSynthesis.speak(emp);
                window.speechSynthesis.speak(msg);
            }
            else {
                console.error("Web Speech API is not supported in this browser.");
            }
        };

        whenReady(async () => {
            this.uiService.block();
            const clock = this.startClock();
            const data = this.loadData();
            const msg = this.loadMessages();
            const vid = this.loadVideo();

            try {
                await Promise.all([clock, data, msg, vid]);
                return this.uiService.unblock();
            }
            catch (error) {
                console.error(error);
                location.reload();
            }
            finally {
                this.busService.forceUpdateChannels();
            }
        });
    }

    /**
     * Display clock, adapted from Odoo's Attendance module
     */
    async startClock() {
        this.waitForDOM(".o_mirae_lunch_portal_clock").then(() => {
            this.clock_start = setInterval(function () {
                document.querySelector(".o_mirae_lunch_portal_clock").textContent = new Date().toLocaleTimeString(
                    navigator.language, { hour: "2-digit", minute: "2-digit", second: "2-digit" }
                );
            }, 500);
            document.querySelector(".o_mirae_lunch_portal_clock").textContent = new Date().toLocaleTimeString(
                navigator.language, { hour: "2-digit", minute: "2-digit", second: "2-digit" }
            );
        });
    }

    /**
     * Load and display base data for current date
     * @returns {Promise}
     */
    async loadData() {
        const res = await this.orm.call("mirae.lunch", "load_data", [], {});
        return this.waitForDOM(".o_mirae_lunch_portal_stat").then(() => Promise.all([res]).then(
            (val) => {
                console.log("Successfully loaded data");
                if (val.length) {
                    const data = JSON.parse(val[0]);
                    document.querySelector(".o_mirae_lunch_ticket_qty").textContent = data.ticket_qty;
                    document.querySelector(".o_mirae_lunch_used_qty").textContent = data.used_qty;
                    document.querySelector(".o_mirae_lunch_remain_qty").textContent = data.remain_qty;
                    document.querySelector(".o_mirae_lunch_portal_btn").querySelector("button").addEventListener("click", () => location.reload());
                }
            },
            () => {
                console.error("Server Error");
                location.reload();
            }
        ));
    }

    /**
     * Load all custom messages to be shown to employee
     * @returns {Promise}
     */
    async loadMessages() {
        const res = await this.orm.call("mirae.lunch.message", "load_messages", [], {});
        return Promise.all([res]).then((val) => {
            if (val.length) {
                const data = JSON.parse(val[0]);
                this.message = data;
            }
        });
    }

    /**
     * Load custom video data if configured
     * @returns {Promise}
     */
    async loadVideo() {
        const res = await this.orm.call("mirae.lunch", "load_video", [], {});
        return this.waitForDOM(".o_mirae_lunch_portal_vid").then(() => Promise.all([res]).then(
            (val) => {
                const typelist = ["attachment", "youtube"]
                if (val.length) {
                    const data = JSON.parse(val[0]);
                    if (!data.hasOwnProperty("custom") || data.custom !== true) {
                        return;
                    }
                    if (!data.hasOwnProperty("type") || !typelist.includes(data.type)) {
                        return;
                    }
                    if (!data.hasOwnProperty("source") || data.source === "") {
                        return;
                    }
                    if (data.type === "attachment") {
                        const video = document.createElement("video");
                        const source = document.createElement("source");
                        source.setAttribute("src", data.source);
                        source.setAttribute("type", data.mimetype);
                        video.setAttribute("autoplay", "");
                        video.setAttribute("muted", "");
                        video.setAttribute("loop", "");
                        video.appendChild(source);
                        document.querySelector(".o_mirae_lunch_portal_vid").replaceChildren(video);
                    }
                    if (data.type === "youtube") {
                        const iframe = document.createElement("iframe");
                        iframe.setAttribute("src", data.source);
                        iframe.setAttribute("allowfullscreen", "");
                        iframe.setAttribute("allow", "autoplay");
                        iframe.setAttribute("frameborder", "0");
                        document.querySelector(".o_mirae_lunch_portal_vid").replaceChildren(iframe);
                    }
                }
            },
            () => {
                console.error("Server Error");
                location.reload();
            }
        ));
    }

    /**
     * Wait until the specified DOM element appeared on the document
     * @param {String} selector 
     * @returns {Promise}
     */
    waitForDOM(selector) {
        return new Promise(resolve => {
            if (document.querySelector(selector)) {
                return resolve(document.querySelector(selector));
            }

            const observer = new MutationObserver(_mutations => {
                if (document.querySelector(selector)) {
                    observer.disconnect();
                    resolve(document.querySelector(selector));
                }
            });

            observer.observe(document.body, { childList: true, subtree: true });
        });
    }

    /**
     * Reacts to bus's notification
     * @param {CustomEvent} ev
     * @param {Array} [ev.detail] list of received notifications
     */
    onNotification({ detail: notifications }) {
        for (const { payload, type } of notifications) {
            if (type === "ticket") {
                this.displayData(payload);
            }
        }
    }

    /**
     * Update displayed data from bus's notification
     * @param {Object} data 
     * @returns {Bool}
     */
    displayData(data) {
        if (!data.hasOwnProperty("status") || !this.status.hasOwnProperty(data.status)) {
            data.status = "NA";
        }
        if (!data.hasOwnProperty("message")) {
            data.message = "";
        }

        if (data.hasOwnProperty("display") && data.display === false) {
            return false;
        }

        if (data.hasOwnProperty("employee")) {
            document.querySelector(".o_mirae_lunch_portal_emp").innerHTML = `${this.status[data.status].icon} <span>${data.employee}</span>`;
            document.querySelector(".o_mirae_lunch_portal_msg").textContent = data.message ? data.message : this.randomMessage();
        }

        if (data.hasOwnProperty("title") && !data.hasOwnProperty("employee")) {
            document.querySelector(".o_mirae_lunch_portal_emp").innerHTML = `${this.status[data.status].icon} <span>${data.title}</span>`;
            document.querySelector(".o_mirae_lunch_portal_msg").textContent = data.message;
        }

        document.querySelector(".o_mirae_lunch_ticket_qty").textContent = data.ticket_qty;
        document.querySelector(".o_mirae_lunch_used_qty").textContent = data.used_qty;
        document.querySelector(".o_mirae_lunch_remain_qty").textContent = data.remain_qty;

        document.querySelector(".o_mirae_lunch_portal_data").style.cssText = `background: ${this.status[data.status].bg}; display: flex;`;

        if (data.hasOwnProperty("employee")) {
            this.reciteInfo();
        }

        if (data.cont === true) {
            clearTimeout(this.timeoutID);
            this.timeoutID = setTimeout(() => {
                document.querySelector(".o_mirae_lunch_portal_data").style.cssText = "display: none;";
            }, 5000);
        }

        return true;
    }
}

LunchPortal.template = "mirae_lunch.MiraeLunchPortal";

registry.category("actions").add("mirae_lunch_portal", LunchPortal);
