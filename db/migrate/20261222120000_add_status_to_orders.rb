class AddStatusToOrders < ActiveRecord::Migration[6.0]
  def up
    add_column :orders, :status, :string, null: false, default: 'received'
    execute "UPDATE orders SET status = 'completed'"
    add_index :orders, :status
    add_index :order_payment_infos, :order_id
    add_index :order_delivery_infos, :order_id
  end

  def down
    remove_index :order_delivery_infos, :order_id
    remove_index :order_payment_infos, :order_id
    remove_index :orders, :status
    remove_column :orders, :status
  end
end
