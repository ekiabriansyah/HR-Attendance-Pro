/** @odoo-module */
import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
export class WzPayrollListController extends ListController {
   setup() {
       super.setup();
   }
   OnAPayrolltListClick() {
    this.actionService.doAction({
       type: 'ir.actions.act_window',
       res_model: 'wz.posted.payroll',
       name :'Form Create Batch Payroll',
       view_mode: 'form',
       view_type: 'form',
       views: [[false, 'form']],
       target: 'new',
       res_id: false,
   });
   }
   OnGeneratePayrolltListClick() {
      this.actionService.doAction({
      type: 'ir.actions.act_window',
      res_model: 'wz.pay.temporary',
      name :'Generate or View Payroll',
      view_mode: 'form',
      view_type: 'form',
      views: [[false, 'form']],
      target: 'new',
      res_id: false,
      });
   }
}
registry.category("views").add("button_in_tree_posted", {
   ...listView,
   Controller: WzPayrollListController,
   buttonTemplate: "button_payroll_list.ListView.Buttons",
});

registry.category("views").add("button_in_tree_generate", {
   ...listView,
   Controller: WzPayrollListController,
   buttonTemplate: "button_generate_payroll_list.ListView.Buttons",
});