/** @odoo-module */
import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
export class WzPrintPayrollController extends ListController {
   setup() {
       super.setup();
   }
   OnPrintPayrolltListClick() {
      this.actionService.doAction({
         type: 'ir.actions.act_window',
         res_model: 'wz.report.payroll',
         name :'Form Print Batch Payroll',
         view_mode: 'form',
         view_type: 'form',
         views: [[false, 'form']],
         target: 'new',
         res_id: false,
      });
   }
}
registry.category("views").add("button_in_tree_print", {
   ...listView,
   Controller: WzPrintPayrollController,
   buttonTemplate: "button_print_payroll_list.ListView.Buttons",
});