/** @odoo-module */
import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
export class AteendanceListController extends ListController {
   setup() {
       super.setup();
   }
   OnAttendancetListClick() {
    this.actionService.doAction({
       type: 'ir.actions.act_window',
       res_model: 'create.attendance.wizard',
       name :'Create Attendance',
       view_mode: 'form',
       view_type: 'form',
       views: [[false, 'form']],
       target: 'new',
       res_id: false,
   });
}
}
registry.category("views").add("button_in_tree", {
   ...listView,
   Controller: AteendanceListController,
   buttonTemplate: "button_attendance_list.ListView.Buttons",
});