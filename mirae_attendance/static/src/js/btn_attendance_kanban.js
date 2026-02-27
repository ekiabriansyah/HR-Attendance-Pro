/** @odoo-module */
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { registry } from '@web/core/registry';
import { kanbanView } from '@web/views/kanban/kanban_view';
export class ContractKanbanController extends KanbanController {
   setup() {
       super.setup();
   }
   OnAttendancetKanbanClick() {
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
registry.category("views").add("button_in_kanban", {
   ...kanbanView,
   Controller: ContractKanbanController,
   buttonTemplate: "button_attendance_kanban.KanbanView.Buttons",
});